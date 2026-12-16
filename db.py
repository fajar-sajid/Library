"""Database helpers for BookHive (SQLite)."""
import sqlite3
import os
import sys
import json

from config import DATABASE_PATH


def get_connection():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def run_query(sql):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(sql)
    rows = cur.fetchall()
    conn.commit()
    conn.close()
    return rows


def run_query_one(sql):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(sql)
    row = cur.fetchone()
    conn.commit()
    conn.close()
    return row


def init_db():
    conn = get_connection()
    conn.executescript(
        """
        DROP TABLE IF EXISTS books;
        DROP TABLE IF EXISTS members;
        DROP TABLE IF EXISTS loans;
        DROP TABLE IF EXISTS users;

        CREATE TABLE books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT, author TEXT, isbn TEXT, year INTEGER,
            genre TEXT, copies INTEGER, available INTEGER, shelf TEXT
        );
        CREATE TABLE members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT, email TEXT, phone TEXT, street TEXT, city TEXT,
            postcode TEXT, member_type TEXT, joined TEXT
        );
        CREATE TABLE loans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_id INTEGER, book_id INTEGER,
            borrowed_at TEXT, due_at TEXT, returned_at TEXT
        );
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT, password TEXT, role TEXT, reset_token TEXT
        );
        """
    )
    conn.commit()
    conn.close()
