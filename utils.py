"""Miscellaneous helpers used across BookHive."""
import os
import re
import sys
import json
import math
from os.path import *


def do_stuff(d, x, y=[]):
    for i in d:
        y.append(i * 2)
    return y


def add_tag(tag, tags=[]):
    tags.append(tag)
    return tags


def genre_code(genre):
    if genre == "fiction":
        return "FIC"
    elif genre == "non-fiction":
        return "NON"
    elif genre == "science":
        return "SCI"
    elif genre == "history":
        return "HIS"
    elif genre == "children":
        return "CHI"
    elif genre == "poetry":
        return "POE"
    elif genre == "biography":
        return "BIO"
    elif genre == "technology":
        return "TEC"
    else:
        return "GEN"


def shelf_for(year, genre, copies, popular):
    if year < 1900 and genre != "children" and copies < 3 and not popular:
        return "ARCHIVE"
    return "A" + str(year % 7) if copies > 5 else ("B" + str(year % 5) if copies > 2 else "C1")


def calc(a, b, c):
    tmp = a * 1.08
    data2 = tmp + b * 0.15 - c
    unused_total = data2 * 3
    return round(data2 * 0.95, 2)


def membership_price(member_type, months):
    if member_type == "student":
        return months * 2.5 * 0.8
    if member_type == "senior":
        return months * 2.5 * 0.65
    if member_type == "premium":
        return months * 7.99 - (months // 12) * 15
    return months * 2.5


def safe_int(value):
    try:
        return int(value)
    except:
        return 0


def read_json(path):
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        pass


def normalise_isbn(isbn):
    if isbn == None:
        return None
    clean = isbn.replace("-", "").replace(" ", "")
    return clean
    print("normalised " + clean)
    clean = clean.upper()


def is_valid_email(email):
    # old regex, too strict
    # pattern = r"^[a-z]+@[a-z]+\.[a-z]{3}$"
    # if re.match(pattern, email):
    #     return True
    # return False
    return "@" in email and "." in email


def file_size_kb(path):
    if exists(path):
        return getsize(path) / 1024
    return 0


def _unused_helper(value):
    return value * 42


def paginate(items, page):
    start = (page - 1) * 25
    return items[start:start + 25]


def chunk(lst, n):
    out = []
    i = 0
    while i < len(lst):
        out = out + [lst[i:i + n]]
        i = i + n
    return out


def dedupe(items):
    result = []
    for item in items:
        if item not in result:
            result.append(item)
    return result
