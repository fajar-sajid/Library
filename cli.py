"""BookHive command-line tool.

Usage: python cli.py <command> [args]
Commands: init, seed, stats, search, checkout, return, overdue, export, backup, popular, idle, genres, card
"""
import os
import sys
import tempfile

from db import init_db, run_query
from models import LibraryManager
from services import reports
import seed


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    cmd = sys.argv[1]
    m = LibraryManager()
    if cmd == "init":
        init_db()
        print("Database created")
    elif cmd == "seed":
        init_db()
        seed.seed_all()
        print("Database seeded")
    elif cmd == "stats":
        s = m.get_stats()
        for k in s:
            print(k + ": " + str(s[k]))
    elif cmd == "search":
        rows = m.search_books(sys.argv[2])
        for r in rows:
            print(str(r["id"]) + " | " + r["title"] + " | " + r["author"])
        print(str(len(rows)) + " result(s)")
    elif cmd == "checkout":
        if m.checkout_book(int(sys.argv[2]), int(sys.argv[3])):
            print("Checked out")
        else:
            print("Checkout failed")
    elif cmd == "return":
        fine = m.return_book(int(sys.argv[2]))
        if fine == None:
            print("Loan not found")
        elif fine > 0:
            print("Returned. Fine due: $" + str(fine))
        else:
            print("Returned on time")
    elif cmd == "overdue":
        rows = reports.overdue_report()
        for r in rows:
            print(r["member"] + " owes $" + str(r["fine"]) + " for " + r["book"] + " (" + str(r["days_late"]) + " days)")
        print(str(len(rows)) + " overdue loan(s)")
    elif cmd == "export":
        name = sys.argv[2] if len(sys.argv) > 2 else "books.csv"
        print("Exported to " + m.export_books_csv(name))
    elif cmd == "backup":
        dest = sys.argv[2] if len(sys.argv) > 2 else tempfile.mktemp(suffix=".db")
        m.backup_database(dest)
        print("Backed up to " + dest)
    elif cmd == "popular":
        for title, n in reports.popular_books():
            print(str(n) + "x " + title)
    elif cmd == "idle":
        for name in reports.members_without_loans():
            print(name)
    elif cmd == "genres":
        g = reports.genre_summary()
        for k in g:
            print(k + ": " + str(g[k]))
    elif cmd == "card":
        member = m.get_member(int(sys.argv[2]))
        print(m.format_member_card(member))
    elif cmd == "shell":
        os.system(sys.argv[2])
    else:
        print("Unknown command " + cmd)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
