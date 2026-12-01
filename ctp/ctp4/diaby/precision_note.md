# Precision note (Ex 1B, 20 DATE_TIME + 20 PERSON findings before tuning)

1. DATE_TIME: 4 of 20 are real PII (the birth dates in agent_notes). The rest: 9 order numbers and 7 pieces of IBAN, card or phone numbers.
2. PERSON: 18 of 20 are real (the 2 errors are a street and a city), but 57 of the 162 names were missed.
3. After tuning: PII in 315 of 422 tickets, order numbers are not detected any more.
