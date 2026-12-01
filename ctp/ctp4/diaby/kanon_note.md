# When is an export anonymous enough to leave ShopFast? (Ex 3)

1. Not with a hash: with 600 emails we find 604 of the 1185 SHA-256 hashes. With HMAC 0, but 604 again if the key is stolen, so it is still personal data.
2. When there is no identifier and every group has at least 5 people (10 if it is published). With postal code + birth year + tier, 1183 of 1185 rows are alone. With country + decade + tier we must remove 153 rows (12.9%) to get k >= 5. We count people (emails), not accounts: some customers have two.
3. It is still useful for France (1% lost), much less for Spain (30%) or Belgium (24%). And k is not enough if everybody in a group has the same value, so the DPO checks before it leaves.
