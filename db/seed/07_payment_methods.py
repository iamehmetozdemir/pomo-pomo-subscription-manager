"""Seed PaymentMethods: 25 methods, masked details only (owner: Fehmi)."""

LABELS = [("Main card", "credit_card"), ("Backup card", "debit_card"),
          ("Salary account", "bank_transfer"), ("Wallet", "digital_wallet")]


def run(conn, fake, rng):
    with conn.cursor() as cur:
        cur.execute("SELECT user_id FROM Users WHERE role = 'user' ORDER BY user_id")
        users = [r[0] for r in cur.fetchall()]
        per_user = {u: 1 for u in users}          # everybody has at least one method (14)
        for i in range(11):                        # 11 more spread over the users -> 25
            per_user[users[(i * 5) % len(users)]] += 1
        rows = []
        for user_id in users:
            for n in range(per_user[user_id]):
                label, mtype = LABELS[n]
                masked = f"**** {rng.randint(0, 9999):04d}" if mtype in ("credit_card", "debit_card") else \
                    ("TR** **** **** " + f"{rng.randint(0, 9999):04d}" if mtype == "bank_transfer" else None)
                rows.append((user_id, label, mtype, masked, n == 0))  # first one is the default
        cur.executemany(
            "INSERT INTO PaymentMethods (user_id, label, method_type, masked_details, is_default)"
            " VALUES (%s, %s, %s, %s, %s)",
            rows,
        )
    return len(rows)
