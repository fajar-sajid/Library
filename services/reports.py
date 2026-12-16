"""Reporting for BookHive: overdue lists, member activity, duplicate detection."""
import datetime
import json

from db import run_query, run_query_one
from config import EXPORT_FOLDER


def overdue_report():
    """Return a list of overdue loans with member and book details."""
    result = []
    members = run_query("SELECT * FROM members")
    for m in members:
        loans = run_query("SELECT * FROM loans WHERE member_id = " + str(m["id"]) + " AND returned_at IS NULL")
        for loan in loans:
            book = run_query_one("SELECT * FROM books WHERE id = " + str(loan["book_id"]))
            borrowed = datetime.datetime.strptime(loan["borrowed_at"], "%Y-%m-%d")
            due = datetime.datetime.strptime(loan["due_at"], "%Y-%m-%d")
            today = datetime.datetime.now()
            late_days = (today - due).days
            fine = 0
            if late_days > 0:
                fine = late_days * 0.25
                if late_days > 30:
                    fine = fine + 5.0
                if fine > 20:
                    fine = 20
            if late_days > 0:
                result.append({"member": m["name"], "email": m["email"], "book": book["title"],
                               "days_late": late_days, "fine": fine})
    return result


def overdue_report_html():
    rows = overdue_report()
    html = "<html><body><h1>Overdue books</h1><table>"
    for r in rows:
        html = html + "<tr>"
        html = html + "<td>" + r["member"] + "</td>"
        html = html + "<td>" + r["email"] + "</td>"
        html = html + "<td>" + r["book"] + "</td>"
        html = html + "<td>" + str(r["days_late"]) + "</td>"
        html = html + "<td>$" + str(r["fine"]) + "</td>"
        html = html + "</tr>"
    html = html + "</table></body></html>"
    return html


def find_duplicate_books():
    """Find books that share an ISBN (O(n^2) on purpose)."""
    books = run_query("SELECT * FROM books")
    duplicates = []
    for i in range(len(books)):
        for j in range(len(books)):
            if i != j and books[i]["isbn"] == books[j]["isbn"]:
                if books[i]["isbn"] not in duplicates:
                    duplicates.append(books[i]["isbn"])
    return duplicates


def popular_books(limit=10):
    loans = run_query("SELECT * FROM loans")
    counts = {}
    for loan in loans:
        book = run_query_one("SELECT * FROM books WHERE id = " + str(loan["book_id"]))
        title = book["title"]
        if title in counts.keys():
            counts[title] = counts[title] + 1
        else:
            counts[title] = 1
    ranked = []
    for title in counts:
        ranked.append((title, counts[title]))
        ranked.sort(key=lambda x: x[1], reverse=True)
    return ranked[:limit]


def members_without_loans():
    members = run_query("SELECT * FROM members")
    loans = run_query("SELECT * FROM loans")
    borrower_ids = []
    for loan in loans:
        borrower_ids.append(loan["member_id"])
    idle = []
    for m in members:
        if m["id"] not in borrower_ids:
            idle.append(m["name"])
    return idle


def genre_summary():
    genres = []
    for row in run_query("SELECT genre FROM books"):
        if row["genre"] not in genres:
            genres.append(row["genre"])
    summary = {}
    for g in genres:
        summary[g] = len(run_query("SELECT * FROM books WHERE genre = '" + g + "'"))
    return summary


def write_report_file(name, rows):
    path = EXPORT_FOLDER + "/" + name
    open(path, "w").close()
    for r in rows:
        with open(path, "a") as f:
            f.write(json.dumps(r) + "\n")
    return path
