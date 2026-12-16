# BookHive Library (intentionally bad code)

BookHive is a small library management system: a Flask web API plus a command-line tool, backed by SQLite. It manages books, members, loans, fines, reports and reminders.

**It is deliberately full of code smells, security vulnerabilities and performance problems.** It exists only as a test target for Kaizen.ai scans and refactoring. Do not deploy it or expose it to a network. All secrets in it are fake.

## Run it

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

python cli.py seed                # creates bookhive.db with 120 books, 40 members, 150 loans
python cli.py stats
python cli.py overdue
python cli.py search River
python cli.py checkout 3 5        # member 3 borrows book 5
python cli.py card 2

python app.py                     # web API on http://localhost:5000
```

Some endpoints to try: `/`, `/books/search?q=River`, `/books/3`, `/reports/overdue`, `/reports/overdue?format=html`, `/reports/popular`, `/notify`.

SQL injection that actually works (login bypass):

```bash
curl -X POST localhost:5000/login -d "username=' OR '1'='1' --" -d "password=x"
```

## Layout

| File | What it does |
|---|---|
| `app.py` | Flask routes (books, members, loans, login, admin, reports) |
| `cli.py` | Command-line tool |
| `models.py` | `Book`, `Member` and the `LibraryManager` god class |
| `db.py` | SQLite connection and query helpers |
| `config.py` | Settings and (hardcoded) secrets |
| `utils.py` | Miscellaneous helpers |
| `seed.py` | Sample data |
| `services/auth.py` | Login, password hashing, session cookies |
| `services/reports.py` | Overdue, popular, duplicate and genre reports |
| `services/notifications.py` | SMS reminders and fine payments |

## Planted issues (answer key)

Line numbers are for this version of the files. Roughly 100 issues in total.

### Security

| # | File : line | Function | Issue |
|---|---|---|---|
| S1 | `config.py:5-17` | module | Hardcoded secrets: Flask secret key, admin password, SMTP password, AWS keys, payment API key |
| S2 | `models.py:66-68`, `87-89`, `128-130`, `149-155`, `158-161` | `add_book`, `update_book`, `search_books`, `add_member`, `update_member_address` | SQL injection by string concatenation |
| S3 | `models.py:191-253` | `checkout_book` | SQL injection (ids concatenated into SQL) |
| S4 | `models.py:105-115`, `166-171`, `185-189`, `255-274`, `296-297`, `372-379` | various | More SQL injection (`delete_book`, `get_book`, `get_member`, `delete_member`, `return_book`, `get_member_loans`, `create_user`, `generate_reset_token`) |
| S5 | `app.py:40-44`, `55-57` | `get_book`, `member_loans` | SQL injection straight from the URL path |
| S6 | `services/auth.py:20-28` | `login` | SQL injection in login (bypass shown above); plain `==` comparison of admin password |
| S7 | `services/reports.py:91-99` | `genre_summary` | SQL injection (second-order, value from the DB) |
| S8 | `app.py:100-102` | `calc_fine` | `eval()` on a query parameter (remote code execution) |
| S9 | `app.py:106-109` | `ping` | Shell injection: `subprocess.check_output(..., shell=True)` with user input |
| S10 | `models.py:356-358`, `app.py:113-116` | `backup_database`, `backup` | Shell injection: `os.system("cp " + ...)` with a user-supplied path |
| S11 | `cli.py:76-77` | `main` | `os.system(sys.argv[2])` runs arbitrary commands |
| S12 | `app.py:120-123` | `upload_settings` | Insecure deserialization: `pickle.loads` of request data |
| S13 | `services/auth.py:39-44`, `app.py:78-83` | `encode_session`, `decode_session`, `me` | Session stored as a pickled cookie and unpickled from the client |
| S14 | `models.py:364-367` | `load_settings` | `pickle.load` from a file |
| S15 | `app.py:127-129` | `import_config` | Unsafe YAML: `yaml.load(..., Loader=yaml.Loader)` |
| S16 | `app.py:93-96` | `download` | Path traversal: `?file=../config.py` |
| S17 | `app.py:133-137` | `upload` | Path traversal in upload filename; no type or size check |
| S18 | `app.py:87-89` | `greet` | Server-side template injection / XSS via `render_template_string` |
| S19 | `services/reports.py:34-46` | `overdue_report_html` | Stored XSS: DB values put into HTML unescaped |
| S20 | `app.py:163-164` | `goto` | Open redirect |
| S21 | `models.py:369-370`, `services/auth.py:12-17` | `hash_password`, `hash_pw`, `hash_pw_legacy` | Weak hashing: unsalted MD5 and SHA-1 for passwords |
| S22 | `models.py:376-379`, `services/auth.py:31-36` | `generate_reset_token`, `make_session_token` | Insecure randomness (`random`) for tokens |
| S23 | `services/auth.py:47-48` | `check_api_key` | Non-constant-time secret comparison |
| S24 | `services/auth.py:51-54` | `is_admin` | Authorization by `assert` (removed with `python -O`) |
| S25 | `services/notifications.py:32-34`, `51-56` | `send_sms`, `charge_fine` | TLS verification disabled (`verify=False`); no timeouts |
| S26 | `services/notifications.py:52` | `charge_fine` | Logs full card number and CVV |
| S27 | `app.py:173-176` | `handle_error` | Stack traces returned to the client |
| S28 | `app.py:182`, `config.py:4` | main | `debug=True` on `0.0.0.0` (Werkzeug debugger = RCE) |
| S29 | `cli.py:60` | `main` | `tempfile.mktemp` race condition |
| S30 | `app.py` (all admin routes) | — | No authentication on `/admin/*`, no CSRF protection |

### Code smells

| # | File : line | Function / class | Smell |
|---|---|---|---|
| C1 | `models.py:42-384` | `LibraryManager` | God / large class: 33 methods, ~340 lines; books, members, loans, email, reports, backups and auth in one class |
| C2 | `models.py:191-253` | `checkout_book` | Long method (~60 lines), deep nesting (8 levels), high cyclomatic complexity |
| C3 | `models.py:216-229` | `checkout_book` | Long if-elif chain on `member_type` |
| C4 | `models.py:259-269`, `277-287`; `services/reports.py:17-27`; `services/notifications.py:16-26` | `return_book`, `calculate_fine`, `overdue_report`, `build_reminders` | Duplicate code: the fine calculation copied four times |
| C5 | `models.py:58-96` | `add_book`, `update_book` | Duplicate validation block |
| C6 | `models.py:132-146` | `find_books_by_author`, `find_books_by_genre` | Near-duplicate functions |
| C7 | `models.py:58`, `78`, `149`; `services/notifications.py:51` | `add_book`, `update_book`, `add_member`, `charge_fine` | Long parameter lists (6-7 params) |
| C8 | `models.py:149`, `158`, `163` | `add_member`, `update_member_address`, `format_address` | Data clump: `street, city, postcode` |
| C9 | `models.py:58`, `78`, `98` | `add_book`, `update_book`, `validate_book` | Data clump: `title, author, isbn, year` |
| C10 | `models.py:173-183` | `format_member_card` | Feature envy (uses `member` 9 times, `self` never) |
| C11 | `models.py:290-294`, `utils.py:104-105` | `_old_calculate_fine`, `_unused_helper` | Dead code: unused private functions |
| C12 | `models.py:13`, `utils.py:7` | module | Wildcard imports |
| C13 | `models.py:4`, `db.py:3-5`, `utils.py:2-3`, `utils.py:6` | module | Unused imports (`json` in models; `os`, `sys`, `json` in db; `os`, `re`, `math` in utils) |
| C14 | `models.py:259`, `277`; `services/reports.py:17`; `services/notifications.py:16`; `utils.py:51` | various | Unused variables (`borrowed`, `unused_total`) |
| C15 | `utils.py:85-86` | `normalise_isbn` | Unreachable code after `return` |
| C16 | `utils.py:90-94` | `is_valid_email` | Commented-out code |
| C17 | `utils.py:10`, `16` | `do_stuff`, `add_tag` | Mutable default arguments |
| C18 | `utils.py:65-69`, `models.py:315-316` | `safe_int`, `send_overdue_emails` | Bare `except:` (second one also swallows) |
| C19 | `utils.py:72-77`, `models.py:351-352`, `services/notifications.py:45-46` | `read_json`, `import_books_csv`, `send_all` | Swallowed exceptions (`except Exception: pass`) |
| C20 | `models.py:59`, `99`, `112`, `168`, `212`, `257`, `329`; `utils.py:81`; `cli.py:45`; `app.py:42` | various | Comparison to `None` with `==` |
| C21 | `utils.py:21-39` | `genre_code` | Long if-elif chain (9 branches); should be a dict |
| C22 | `utils.py:42-45` | `shelf_for` | Complex condition (4 operands) and nested ternary |
| C23 | `utils.py:48-62`, `108-110`; `models.py:64`, `198-229`, `263-268` | `calc`, `membership_price`, `paginate`, loans | Magic numbers (1.08, 0.15, 0.95, 0.65, 7.99, 25, 1450, 2030, 14, 30, 45, 0.25, 20...) |
| C24 | `utils.py:10`, `48-51`, `113` | `do_stuff`, `calc`, `chunk` | Poor naming (`do_stuff`, `d`, `x`, `tmp`, `data2`, `calc`, `lst`); unused parameter `x` |
| C25 | `app.py:168-170` | `whoami` | Message chain (`.get().split()[0].strip().lower()`) |
| C26 | `cli.py:16-81` | `main` | Long method and 15-branch if-elif dispatch |
| C27 | `services/auth.py:12-17` | `hash_pw`, `p` | Poor naming |
| C28 | `models.py:17`, `30` | `Book`, `Member` | `id` shadows a built-in; 9-parameter constructors |
| C29 | everywhere | — | `print` for error handling, no logging; booleans instead of exceptions |

### Performance

| # | File : line | Function | Issue |
|---|---|---|---|
| P1 | `services/reports.py:9-31` | `overdue_report` | N+1 queries: one query per member, then one per loan |
| P2 | `services/reports.py:61-75` | `popular_books` | N+1 query per loan; `sort()` inside the loop; `in counts.keys()` |
| P3 | `services/reports.py:91-99` | `genre_summary` | One `SELECT *` per genre just to count; list used as a set |
| P4 | `models.py:300-317` | `send_overdue_emails` | N+1 (`get_member`, `get_book` per loan); new SMTP connection per email |
| P5 | `services/notifications.py:11-29` | `build_reminders` | N+1 member query per loan |
| P6 | `services/reports.py:49-58` | `find_duplicate_books` | O(n²) nested loops plus O(n) `not in list` |
| P7 | `services/reports.py:78-88`, `utils.py:122-127` | `members_without_loans`, `dedupe` | List membership in a loop instead of a set (O(n·m)) |
| P8 | `services/reports.py:34-46`, `models.py:173-183`, `services/auth.py:31-36` | `overdue_report_html`, `format_member_card`, `make_session_token` | String concatenation in loops |
| P9 | `utils.py:113-119` | `chunk` | List concatenation in a loop (quadratic copying) |
| P10 | `models.py:334-341` | `export_books_csv` | File opened and closed once per row |
| P11 | `services/reports.py:102-108` | `write_report_file` | File reopened for every row |
| P12 | `models.py:381-384` | `log_action` | Log file opened on every call |
| P13 | `db.py:16-33` | `run_query`, `run_query_one` | New SQLite connection for every query; `commit` after reads |
| P14 | `models.py:320-332` | `get_stats` | Loads whole tables to count in Python instead of `COUNT`/`SUM` |
| P15 | `models.py:132-146` | `find_books_by_*` | Loads every book and filters in Python instead of `WHERE` |
| P16 | `models.py:343-354`, `seed.py:20-45` | `import_books_csv`, `seed_all` | One connection and commit per inserted row |
| P17 | `models.py:117-126` | `get_all_books` | Unbounded `SELECT *`, cache never invalidated by other writers |
| P18 | `db.py:36-67` | `init_db` | No indexes on `loans.member_id`, `loans.book_id`, `books.isbn` |
