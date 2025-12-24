import re

# Read the file
with open(r'c:\Users\AKASH A\OneDrive\Desktop\STUDYMATE Project\StudyMate Project v1\main.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Update the first SQL query to include session_start and session_end
old_sql1 = """    c.execute(\"\"\"
        SELECT t.id, t.title, t.description, t.duration, t.created_by, t.created_at,
               t.scheduled_datetime, u.username, u.name,
               COUNT(DISTINCT w.id) as willingness_count,
               IFNULL(t.category, ''),
               ROUND(AVG(r.rating), 2) as avg_rating,
               COUNT(r.id) as ratings_count
        FROM topics t
        LEFT JOIN users u ON t.created_by = u.id
        LEFT JOIN willingness w ON t.id = w.topic_id
        LEFT JOIN ratings r ON t.id = r.topic_id
        GROUP BY t.id
        ORDER BY t.created_at DESC
    \"\"\")"""

new_sql1 = """    c.execute(\"\"\"
        SELECT t.id, t.title, t.description, t.duration, t.created_by, t.created_at,
               t.scheduled_datetime, u.username, u.name,
               COUNT(DISTINCT w.id) as willingness_count,
               IFNULL(t.category, ''),
               ROUND(AVG(r.rating), 2) as avg_rating,
               COUNT(r.id) as ratings_count,
               t.session_start, t.session_end
        FROM topics t
        LEFT JOIN users u ON t.created_by = u.id
        LEFT JOIN willingness w ON t.id = w.topic_id
        LEFT JOIN ratings r ON t.id = r.topic_id
        GROUP BY t.id
        ORDER BY t.created_at DESC
    \"\"\")"""

content = content.replace(old_sql1, new_sql1)

# Update the second SQL query for my_topics
old_sql2 = """    c.execute(\"\"\"
        SELECT t.id, t.title, t.description, t.duration, t.created_by, t.created_at, t.scheduled_datetime,
               COUNT(DISTINCT w.id) as willingness_count,
               IFNULL(t.category, ''),
               ROUND(AVG(r.rating), 2) as avg_rating,
               COUNT(r.id) as ratings_count
        FROM topics t
        LEFT JOIN willingness w ON t.id = w.topic_id
        LEFT JOIN ratings r ON t.id = r.topic_id
        WHERE t.created_by = ?
        GROUP BY t.id
        ORDER BY t.created_at DESC
    \"\"\", (user['id'],))"""

new_sql2 = """    c.execute(\"\"\"
        SELECT t.id, t.title, t.description, t.duration, t.created_by, t.created_at, t.scheduled_datetime,
               COUNT(DISTINCT w.id) as willingness_count,
               IFNULL(t.category, ''),
               ROUND(AVG(r.rating), 2) as avg_rating,
               COUNT(r.id) as ratings_count,
               t.session_start, t.session_end
        FROM topics t
        LEFT JOIN willingness w ON t.id = w.topic_id
        LEFT JOIN ratings r ON t.id = r.topic_id
        WHERE t.created_by = ?
        GROUP BY t.id
        ORDER BY t.created_at DESC
    \"\"\", (user['id'],))"""

content = content.replace(old_sql2, new_sql2)

# Write back
with open(r'c:\Users\AKASH A\OneDrive\Desktop\STUDYMATE Project\StudyMate Project v1\main.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("Successfully updated main.py to fetch session_start and session_end!")
