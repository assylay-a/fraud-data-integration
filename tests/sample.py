"""Makes a small file set in customer A's format, with known problems planted.

Nothing here comes from the real datasets.
"""
from __future__ import annotations

import csv
import random

T_HEAD = ["User", "Card", "Year", "Month", "Day", "Time", "Amount", "Use Chip", "Merchant Name",
          "Merchant City", "Merchant State", "Zip", "MCC", "Errors?", "Is Fraud?"]
CARD_NUMBERS = [f"400000000000{n:04d}" for n in range(6)]


def write(path, head, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(head)
        w.writerows(rows)


def customer_a(folder) -> None:
    rng = random.Random(1)
    rows = []
    for user in range(3):
        for card in range(2):
            for month in range(1, 7):
                for day in range(1, 29):
                    for _ in range(rng.choice([0, 1, 1, 3])):
                        online = rng.random() < 0.2
                        # Few distinct minutes, so that ties and exact window edges occur.
                        time = f"{rng.choice([9, 10]):02d}:{rng.choice([0, 5, 10, 20]):02d}"
                        rows.append([
                            user, card, 2015, month, day, time, f"${rng.uniform(1, 300):.2f}",
                            "Online Transaction" if online else "Swipe Transaction", rng.randint(-9, 9),
                            "ONLINE" if online else "Boston", "" if online else "MA",
                            "" if online else "2116.0", 5411,
                            "Insufficient Balance," if rng.random() < 0.1 else "",
                            "Yes" if rng.random() < 0.05 else "No"])
    rows.sort(key=lambda r: (r[0], r[1], r[3], r[4], r[5]))
    rows.append([0, 0, 2015, 6, 28, "11:00", "$-50.00", "Swipe Transaction", 5, "Rome", "Italy", "", 5541, "", "No"])
    rows.append(rows[-1])                                                     # exact duplicate
    rows.append([0, 0, 2015, 6, 28, "11:30", "n/a", *rows[-2][7:]])           # bad amount
    rows.append([0, 0, 2015, 13, 40, "11:30", "$5.00", *rows[-3][7:]])        # bad date
    rows.append([9, 9, 2015, 6, 28, "11:30", "$5.00", *rows[-4][7:]])         # unknown card
    write(folder / "credit_card_transactions-ibm_v2.csv", T_HEAD, rows)
    write(folder / "sd254_cards.csv", ["User", "CARD INDEX", "Card Type", "Card Number", "CVV"],
          [[u, c, "Credit", CARD_NUMBERS[u * 2 + c], "123"] for u in range(3) for c in range(2)])
    write(folder / "sd254_users.csv", ["Person", "State"], [["P", "MA"], ["Q", "NY"], ["R", "CA"]])


def customer_b(folder) -> None:
    rng = random.Random(2)
    head = ["Time", *[f"V{i}" for i in range(1, 29)], "Amount", "Class"]
    write(folder / "creditcard.csv", head,
          [[n, *[f"{rng.gauss(0, 1):.4f}" for _ in range(28)], f"{rng.uniform(1, 99):.2f}", int(n % 100 == 0)]
           for n in range(500)])
