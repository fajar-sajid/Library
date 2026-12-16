"""Fill the BookHive database with sample data."""
import random
import datetime

from db import run_query
from models import LibraryManager

TITLES = ["The Silent River", "Code of Shadows", "A Brief History of Tea", "Mountains of Glass",
          "The Last Algorithm", "Gardens of Lahore", "Night Train to Quetta", "Python for Poets",
          "The Copper Key", "Letters to Nowhere", "Stars Over Karakoram", "The Clockmaker Son",
          "Data and Destiny", "Monsoon Diaries", "The Paper Kingdom", "Echoes in the Library"]
AUTHORS = ["A. Rahman", "S. Malik", "J. Carter", "L. Chen", "F. Siddiqui", "M. Okafor", "R. Patel", "E. Novak"]
GENRES = ["fiction", "non-fiction", "science", "history", "children", "poetry", "biography", "technology"]
FIRST = ["Ali", "Sara", "Omar", "Hina", "John", "Mei", "Bilal", "Ayesha", "Lucas", "Zainab", "Ahmed", "Nora"]
LAST = ["Khan", "Ahmed", "Smith", "Butt", "Lee", "Raza", "Qureshi", "Brown", "Iqbal", "Garcia"]
CITIES = ["Lahore", "Karachi", "Islamabad", "Multan", "Peshawar"]
TYPES = ["student", "staff", "senior", "child", "premium", "guest", "regular"]


def seed_all(n_books=120, n_members=40, n_loans=150):
    random.seed(7)
    m = LibraryManager()
    for i in range(n_books):
        title = random.choice(TITLES) + " Vol. " + str(i % 9 + 1)
        isbn = str(9780000000000 + random.randint(0, 99999))
        m.add_book(title, random.choice(AUTHORS), isbn, random.randint(1950, 2025),
                   random.choice(GENRES), random.randint(1, 6), "S" + str(i % 20))
    for i in range(n_members):
        name = random.choice(FIRST) + " " + random.choice(LAST)
        email = name.lower().replace(" ", ".") + str(i) + "@example.com"
        m.add_member(name, email, "+92300" + str(1000000 + i), str(i + 1) + " Mall Road",
                     random.choice(CITIES), str(54000 + i), random.choice(TYPES))
    for i in range(n_loans):
        member_id = random.randint(1, n_members)
        book_id = random.randint(1, n_books)
        borrowed = datetime.date.today() - datetime.timedelta(days=random.randint(0, 90))
        due = borrowed + datetime.timedelta(days=14)
        returned = "NULL"
        if random.random() < 0.5:
            returned = "'" + (borrowed + datetime.timedelta(days=random.randint(1, 20))).isoformat() + "'"
        run_query("INSERT INTO loans (member_id, book_id, borrowed_at, due_at, returned_at) VALUES ("
                  + str(member_id) + ", " + str(book_id) + ", '" + borrowed.isoformat() + "', '"
                  + due.isoformat() + "', " + returned + ")")
    m.create_user("librarian", "library2024", "librarian")
    m.create_user("intern", "password", "viewer")


if __name__ == "__main__":
    from db import init_db
    init_db()
    seed_all()
    print("Seeded.")
