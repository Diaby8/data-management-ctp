"""CTP 4 - Exercise 1b: find and redact PII hidden in free text with Microsoft Presidio.
Run from 04_CTP4:  python presidio_scan.py
"""
import pandas as pd
from presidio_analyzer import AnalyzerEngine, Pattern, PatternRecognizer
from presidio_analyzer.nlp_engine import NlpEngineProvider
from presidio_analyzer.predefined_recognizers import PhoneRecognizer
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import OperatorConfig

nlp = NlpEngineProvider(nlp_configuration={"nlp_engine_name": "spacy",
                                           "models": [{"lang_code": "en", "model_name": "en_core_web_sm"}]}).create_engine()
analyzer = AnalyzerEngine(nlp_engine=nlp, supported_languages=["en"])
df = pd.read_csv("../shopfast-kit/data/support_tickets.csv", dtype=str, encoding="utf-8").fillna("")


PRIORITY = ["IBAN_CODE", "CREDIT_CARD", "EMAIL_ADDRESS", "ADDRESS", "PHONE_NUMBER", "PERSON"]


def clean(results):
    """If two findings overlap (ex: a card inside an IBAN) keep the first type of PRIORITY."""
    rank = lambda r: PRIORITY.index(r.entity_type) if r.entity_type in PRIORITY else len(PRIORITY)
    kept = []
    for r in sorted(results, key=lambda r: (rank(r), -(r.end - r.start))):
        if not any(r.start < k.end and k.start < r.end for k in kept):
            kept.append(r)
    return sorted(kept, key=lambda r: r.start)


def scan(entities_per_column, threshold, no_overlap):
    hits = []
    for _, row in df.iterrows():
        for col, entities in entities_per_column.items():
            found = analyzer.analyze(text=row[col], language="en", entities=entities, score_threshold=threshold)
            for r in (clean(found) if no_overlap else found):
                hits.append({"ticket_id": row["ticket_id"], "column": col, "entity": r.entity_type,
                             "text": row[col][r.start:r.end], "score": round(r.score, 2)})
    return pd.DataFrame(hits)


# 1. Before tuning
BASE = ["PERSON", "EMAIL_ADDRESS", "PHONE_NUMBER", "IBAN_CODE", "CREDIT_CARD", "DATE_TIME", "LOCATION"]
before = scan({"message": BASE, "agent_notes": BASE}, 0.4, no_overlap=False)
before.to_csv("pii_findings.csv", index=False, encoding="utf-8")
print("BEFORE TUNING\n" + before.groupby(["column", "entity"]).size().to_string())

# 20 DATE_TIME + 20 PERSON findings to read
pd.concat([before[before["entity"] == e].sample(20, random_state=42) for e in ["DATE_TIME", "PERSON"]]) \
  .merge(df[["ticket_id", "message", "agent_notes"]], on="ticket_id") \
  .to_csv("precision_sample.csv", index=False, encoding="utf-8")

# 2. Tuning: BE and ES phones + what Presidio misses in our tickets
analyzer.registry.add_recognizer(PhoneRecognizer(supported_regions=["BE", "ES"]))


def add(entity, *regex, score=0.8):
    analyzer.registry.add_recognizer(PatternRecognizer(
        supported_entity=entity, name=f"shopfast_{entity}", patterns=[Pattern(entity, r, score) for r in regex]))


add("PHONE_NUMBER", r"\+\d{2}[ .]?\d(?:[ .]?\d){7,9}", r"\b0[1-9](?:[ .]?\d{2}){4}\b", score=0.6)
add("PERSON", r"(?<=Thanks, )[^,.\n]+$", r"(?<=Name on the account: )[^.\n]+", r"(?<=\. )[^\W\d_]+$")
add("ADDRESS", r"(?<=New address: ).+?(?=\. Please update)",
    r"\b(?:\d{1,4},? )?(?:rue|avenue|boulevard|chemin|place|impasse|allée) [^.]*?\b\d{5} [^.,\n]+")
add("DATE_OF_BIRTH", r"(?<=born )\d{4}-\d{2}-\d{2}")

# DATE_TIME and LOCATION only gave noise
TUNED = {"message": ["PERSON", "EMAIL_ADDRESS", "PHONE_NUMBER", "IBAN_CODE", "CREDIT_CARD", "ADDRESS"],
         "agent_notes": ["DATE_OF_BIRTH"]}

after = scan(TUNED, 0.4, no_overlap=True)
after.to_csv("pii_findings_tuned.csv", index=False, encoding="utf-8")
print("\nAFTER TUNING\n" + after.groupby(["column", "entity"]).size().to_string())
print("tickets with PII:", after["ticket_id"].nunique(), "of", len(df),
      "| in message:", after[after["column"] == "message"]["ticket_id"].nunique())

# 3. Redact
anonymizer = AnonymizerEngine()
ops = {e: OperatorConfig("replace", {"new_value": f"<{e}>"}) for col in TUNED.values() for e in col}
red = df.copy()
for col, entities in TUNED.items():
    red[col] = [anonymizer.anonymize(text=t, analyzer_results=clean(
        analyzer.analyze(text=t, language="en", entities=entities, score_threshold=0.4)), operators=ops).text
        for t in df[col]]

# customer 10423 is erased (Ex 4), and no customer_id in a shared file
red.loc[red["ticket_id"].isin(["30421", "30422"]), ["message", "agent_notes"]] = "[ERASED]"
red = red.drop(columns="customer_id")
red.to_csv("support_tickets_redacted.csv", index=False, encoding="utf-8")
