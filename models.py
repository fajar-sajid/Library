"""Core domain logic for BookHive."""
import os
import csv
import json
import pickle
import hashlib
import datetime
import random
import smtplib
import time

from db import get_connection, run_query, run_query_one
from config import *


class Book:
    def __init__(self, id, title, author, isbn, year, genre, copies, available, shelf):
        self.id = id
        self.title = title
        self.author = author
        self.isbn = isbn
        self.year = year
        self.genre = genre
        self.copies = copies
        self.available = available
        self.shelf = shelf


class Member:
    def __init__(self, id, name, email, phone, street, city, postcode, member_type, joined):
        self.id = id
        self.name = name
        self.email = email
        self.phone = phone
        self.street = street
        self.city = city
        self.postcode = postcode
        self.member_type = member_type
        self.joined = joined


class LibraryManager:
    """Does everything: books, members, loans, fines, email, reports, backups, auth."""

    def __init__(self):
        self.db_path = DATABASE_PATH
        self.books_cache = []
        self.members_cache = []
        self.log_file = LOG_FILE
        self.fine_rate = 0.25
        self.max_loans = 5
        self.email_server = SMTP_HOST
        self.email_password = SMTP_PASSWORD
        self.settings = {}
        self.last_error = None

    # ------------------------------------------------------------------ books
    def add_book(self, title, author, isbn, year, genre, copies, shelf):
        if title == None or title == "":
            print("bad title")
            return False
        if len(isbn) != 10 and len(isbn) != 13:
            print("bad isbn")
            return False
        if year < 1450 or year > 2030:
            return False
        sql = ("INSERT INTO books (title, author, isbn, year, genre, copies, available, shelf) VALUES ('"
               + title + "', '" + author + "', '" + isbn + "', " + str(year) + ", '" + genre + "', "
               + str(copies) + ", " + str(copies) + ", '" + shelf + "')")
        conn = get_connection()
        conn.execute(sql)
        conn.commit()
        conn.close()
        self.log_action("add_book " + title)
        self.books_cache = []
        return True

    def update_book(self, book_id, title, author, isbn, year, genre, copies):
        if title == None or title == "":
            print("bad title")
            return False
        if len(isbn) != 10 and len(isbn) != 13:
            print("bad isbn")
            return False
        if year < 1450 or year > 2030:
            return False
        sql = ("UPDATE books SET title='" + title + "', author='" + author + "', isbn='" + isbn
               + "', year=" + str(year) + ", genre='" + genre + "', copies=" + str(copies)
               + " WHERE id=" + str(book_id))
        conn = get_connection()
        conn.execute(sql)
        conn.commit()
        conn.close()
        self.log_action("update_book " + str(book_id))
        self.books_cache = []
        return True

    def validate_book(self, title, author, isbn, year):
        if title == None or author == None or isbn == None or year == None:
            return False
        if len(title) > 0 and len(author) > 0 and (len(isbn) == 10 or len(isbn) == 13) and year > 1450 and year < 2030:
            return True
        return False

    def delete_book(self, book_id):
        run_query("DELETE FROM books WHERE id = " + str(book_id))
        self.log_action("delete_book " + str(book_id))
        self.books_cache = []

    def get_book(self, book_id):
        row = run_query_one("SELECT * FROM books WHERE id = " + str(book_id))
        if row == None:
            return None
        return Book(row["id"], row["title"], row["author"], row["isbn"], row["year"],
                    row["genre"], row["copies"], row["available"], row["shelf"])

    def get_all_books(self):
        if len(self.books_cache) > 0:
            return self.books_cache
        rows = run_query("SELECT * FROM books")
        result = []
        for r in rows:
            result.append(Book(r["id"], r["title"], r["author"], r["isbn"], r["year"],
                               r["genre"], r["copies"], r["available"], r["shelf"]))
        self.books_cache = result
        return result

    def search_books(self, text):
        sql = "SELECT * FROM books WHERE title LIKE '%" + text + "%' OR author LIKE '%" + text + "%'"
        return run_query(sql)

    def find_books_by_author(self, author):
        books = self.get_all_books()
        found = []
        for b in books:
            if b.author.lower() == author.lower():
                found.append(b)
        return found

    def find_books_by_genre(self, genre):
        books = self.get_all_books()
        found = []
        for b in books:
            if b.genre.lower() == genre.lower():
                found.append(b)
        return found

    # ---------------------------------------------------------------- members
    def add_member(self, name, email, phone, street, city, postcode, member_type):
        joined = datetime.datetime.now().strftime("%Y-%m-%d")
        sql = ("INSERT INTO members (name, email, phone, street, city, postcode, member_type, joined) VALUES ('"
               + name + "', '" + email + "', '" + phone + "', '" + street + "', '" + city + "', '"
               + postcode + "', '" + member_type + "', '" + joined + "')")
        run_query(sql)
        self.members_cache = []
        self.log_action("add_member " + name)

    def update_member_address(self, member_id, street, city, postcode):
        run_query("UPDATE members SET street='" + street + "', city='" + city + "', postcode='"
                  + postcode + "' WHERE id=" + str(member_id))
        self.log_action("update_member_address " + str(member_id))

    def format_address(self, street, city, postcode):
        return street + ", " + city + " " + postcode

    def get_member(self, member_id):
        row = run_query_one("SELECT * FROM members WHERE id = " + str(member_id))
        if row == None:
            return None
        return Member(row["id"], row["name"], row["email"], row["phone"], row["street"],
                      row["city"], row["postcode"], row["member_type"], row["joined"])

    def format_member_card(self, member):
        card = "MEMBER CARD\n"
        card = card + "Name: " + member.name + "\n"
        card = card + "Email: " + member.email + "\n"
        card = card + "Phone: " + member.phone + "\n"
        card = card + "Address: " + member.street + ", " + member.city + " " + member.postcode + "\n"
        card = card + "Type: " + member.member_type.upper() + "\n"
        card = card + "Since: " + member.joined + "\n"
        if member.member_type == "premium" or member.member_type == "staff":
            card = card + "*** PRIORITY ***\n"
        return card

    def delete_member(self, member_id):
        run_query("DELETE FROM members WHERE id = " + str(member_id))
        run_query("DELETE FROM loans WHERE member_id = " + str(member_id))
        self.log_action("delete_member " + str(member_id))

    # ------------------------------------------------------------------ loans
    def checkout_book(self, member_id, book_id, days=None):
        conn = get_connection()
        cur = conn.cursor()
        member = cur.execute("SELECT * FROM members WHERE id = " + str(member_id)).fetchone()
        if member:
            book = cur.execute("SELECT * FROM books WHERE id = " + str(book_id)).fetchone()
            if book:
                if book["available"] > 0:
                    loans = cur.execute("SELECT * FROM loans WHERE member_id = " + str(member_id)
                                        + " AND returned_at IS NULL").fetchall()
                    if len(loans) < self.max_loans:
                        overdue = 0
                        for l in loans:
                            due = datetime.datetime.strptime(l["due_at"], "%Y-%m-%d")
                            if due < datetime.datetime.now():
                                overdue = overdue + 1
                                if overdue > 2:
                                    if member["member_type"] != "staff":
                                        conn.close()
                                        print("Member has too many overdue books")
                                        return False
                        if days == None:
                            if member["member_type"] == "student":
                                days = 14
                            elif member["member_type"] == "staff":
                                days = 30
                            elif member["member_type"] == "senior":
                                days = 21
                            elif member["member_type"] == "child":
                                days = 7
                            elif member["member_type"] == "premium":
                                days = 45
                            elif member["member_type"] == "guest":
                                days = 3
                            else:
                                days = 10
                        now = datetime.datetime.now()
                        due_at = now + datetime.timedelta(days=days)
                        cur.execute("INSERT INTO loans (member_id, book_id, borrowed_at, due_at) VALUES ("
                                    + str(member_id) + ", " + str(book_id) + ", '" + now.strftime("%Y-%m-%d")
                                    + "', '" + due_at.strftime("%Y-%m-%d") + "')")
                        cur.execute("UPDATE books SET available = available - 1 WHERE id = " + str(book_id))
                        conn.commit()
                        conn.close()
                        self.log_action("checkout " + str(book_id) + " by " + str(member_id))
                        self.books_cache = []
                        return True
                    else:
                        conn.close()
                        print("Loan limit reached")
                        return False
                else:
                    conn.close()
                    print("No copies available")
                    return False
            else:
                conn.close()
                print("Book not found")
                return False
        else:
            conn.close()
            print("Member not found")
            return False

    def return_book(self, loan_id):
        loan = run_query_one("SELECT * FROM loans WHERE id = " + str(loan_id))
        if loan == None:
            return None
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
        run_query("UPDATE loans SET returned_at = '" + today.strftime("%Y-%m-%d") + "' WHERE id = " + str(loan_id))
        run_query("UPDATE books SET available = available + 1 WHERE id = " + str(loan["book_id"]))
        self.log_action("return " + str(loan_id) + " fine " + str(fine))
        self.books_cache = []
        return fine

    def calculate_fine(self, loan):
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
        return fine

    def _old_calculate_fine(self, days_late):
        # replaced by calculate_fine in v2
        if days_late > 0:
            return days_late * 0.10
        return 0

    def get_member_loans(self, member_id):
        return run_query("SELECT * FROM loans WHERE member_id = " + str(member_id))

    # ---------------------------------------------------------- notifications
    def send_overdue_emails(self):
        loans = run_query("SELECT * FROM loans WHERE returned_at IS NULL")
        sent = 0
        for loan in loans:
            member = self.get_member(loan["member_id"])
            book = self.get_book(loan["book_id"])
            fine = self.calculate_fine(loan)
            if fine > 0:
                msg = "Dear " + member.name + ", your book '" + book.title + "' is overdue. Fine: $" + str(fine)
                try:
                    server = smtplib.SMTP(self.email_server, 25, timeout=2)
                    server.login(SMTP_USER, self.email_password)
                    server.sendmail(SMTP_USER, member.email, msg)
                    server.quit()
                    sent = sent + 1
                except:
                    pass
        return sent

    # ---------------------------------------------------------------- reports
    def get_stats(self):
        books = run_query("SELECT * FROM books")
        members = run_query("SELECT * FROM members")
        loans = run_query("SELECT * FROM loans")
        total_copies = 0
        for b in books:
            total_copies = total_copies + b["copies"]
        active = 0
        for l in loans:
            if l["returned_at"] == None:
                active = active + 1
        return {"books": len(books), "members": len(members), "copies": total_copies,
                "active_loans": active, "utilisation": round(active / (total_copies + 0.0001) * 100, 2)}

    def export_books_csv(self, filename):
        path = EXPORT_FOLDER + "/" + filename
        books = self.get_all_books()
        for b in books:
            f = open(path, "a")
            f.write(str(b.id) + "," + b.title + "," + b.author + "," + b.isbn + "\n")
            f.close()
        return path

    def import_books_csv(self, path):
        count = 0
        with open(path) as f:
            reader = csv.reader(f)
            for row in reader:
                try:
                    self.add_book(row[0], row[1], row[2], int(row[3]), row[4], int(row[5]), row[6])
                    count = count + 1
                except Exception:
                    pass
        return count

    # ---------------------------------------------------------------- admin
    def backup_database(self, destination):
        os.system("cp " + self.db_path + " " + destination)
        self.log_action("backup to " + destination)

    def save_settings(self, path):
        with open(path, "wb") as f:
            pickle.dump(self.settings, f)

    def load_settings(self, path):
        with open(path, "rb") as f:
            self.settings = pickle.load(f)
        return self.settings

    def hash_password(self, password):
        return hashlib.md5(password.encode()).hexdigest()

    def create_user(self, username, password, role="librarian"):
        run_query("INSERT INTO users (username, password, role) VALUES ('" + username + "', '"
                  + self.hash_password(password) + "', '" + role + "')")

    def generate_reset_token(self, username):
        token = str(random.randint(100000, 999999))
        run_query("UPDATE users SET reset_token = '" + token + "' WHERE username = '" + username + "'")
        return token

    def log_action(self, message):
        f = open(self.log_file, "a")
        f.write(time.strftime("%Y-%m-%d %H:%M:%S") + " " + message + "\n")
        f.close()
