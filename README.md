# Dance Competition Management System
Stack: HTML, CSS, JavaScript + Python Flask + MySQL 8.

## Run
1. In MySQL Workbench, open your local connection.
2. File > Open SQL Script > schema.sql, then click the lightning icon to run all of it.
3. In a terminal in this folder: `pip install -r requirements.txt`, then `python app.py`
4. Type your MySQL password, then open http://127.0.0.1:5000

Defaults: host 127.0.0.1, port 3306, user root. Change with DB_HOST, DB_PORT, DB_USER, DB_PASSWORD.
Coordinator password: `admin123` (change with ADMIN_PASSWORD).

## Tables
coordinator, dance_category, event, participant, registration, judge, results

- Coordinator 1:N Event, Category 1:N Event
- Participant 1:N Registration, Event 1:N Registration
- Registration 1:N Results, Judge 1:N Results
- `leaderboard` view calculates rank from the average score
- Constraints prevent duplicate registrations; triggers enforce the seat limit

## Scope
For a college demo. Before real use, add per-coordinator accounts, email verification and HTTPS.
