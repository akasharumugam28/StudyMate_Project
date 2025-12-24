import re

# Read the file
with open(r'c:\Users\AKASH A\OneDrive\Desktop\STUDYMATE Project\StudyMate Project v1\templates\home.html', 'r', encoding='utf-8') as f:
    content = f.read()

# Pattern 1: Update "Available Topics" tab scheduled session display (around line 486-493)
# This shows for topics that other users can view
old_pattern1 = '''                <div style="margin-top: 10px;">
                    {% if topic[6] %}
                    <div class="session-status scheduled">
                        📅 📆 Session scheduled: {{ topic[6] }}
                    </div>
                    {% else %}
                    <div class="session-status not-scheduled">
                        ⏳ Session not yet scheduled
                    </div>
                    {% endif %}
                </div>'''

new_pattern1 = '''                <div style="margin-top: 10px;">
                    {% if topic[6] %}
                    <div class="session-status scheduled">
                        📅 Session: {{ topic[6] }}
                        {% if topic[13] and topic[14] %}
                        <br><span style="font-size: 0.9em;">⏰ {{ topic[13] }} - {{ topic[14] }}</span>
                        {% endif %}
                    </div>
                    {% else %}
                    <div class="session-status not-scheduled">
                        ⏳ Session not yet scheduled
                    </div>
                    {% endif %}
                </div>'''

content = content.replace(old_pattern1, new_pattern1)

# Pattern 2: Update "My Posts" tab scheduled session display (around line 573-579)
old_pattern2 = '''                {% if topic[6] %}
                <div style="margin-top: 10px;">
                    <div class="session-status scheduled">
                        📅 📆 Scheduled: {{ topic[6] }}
                    </div>
                </div>
                {% endif %}'''

new_pattern2 = '''                {% if topic[6] %}
                <div style="margin-top: 10px;">
                    <div class="session-status scheduled">
                        📅 Scheduled: {{ topic[6] }}
                        {% if topic[11] and topic[12] %}
                        <br><span style="font-size: 0.9em;">⏰ {{ topic[11] }} - {{ topic[12] }}</span>
                        {% endif %}
                    </div>
                </div>
                {% endif %}'''

content = content.replace(old_pattern2, new_pattern2)

# Pattern 3: Update "Completed Topics" tab (around line 645-651)
old_pattern3 = '''                {% if topic[6] %}
                <div style="margin-top: 10px;">
                    <div class="session-status scheduled">
                        📅 Session was on: {{ topic[6] }}
                    </div>
                </div>
                {% endif %}'''

new_pattern3 = '''                {% if topic[6] %}
                <div style="margin-top: 10px;">
                    <div class="session-status scheduled">
                        📅 Session was on: {{ topic[6] }}
                        {% if topic[14] and topic[15] %}
                        <br><span style="font-size: 0.9em;">⏰ {{ topic[14] }} - {{ topic[15] }}</span>
                        {% endif %}
                    </div>
                </div>
                {% endif %}'''

content = content.replace(old_pattern3, new_pattern3)

# Pattern 4: Update "Joined Classes" tab (around line 686-698)
old_pattern4 = '''                {% if class[6] %}
                <div style="margin-top: 10px;">
                    <div class="session-status scheduled">
                        📅 📆 Session scheduled: {{ class[6] }}
                    </div>
                </div>
                {% else %}
                <div style="margin-top: 10px;">
                    <div class="session-status not-scheduled">
                        ⏳ Session not yet scheduled
                    </div>
                </div>
                {% endif %}'''

new_pattern4 = '''                {% if class[6] %}
                <div style="margin-top: 10px;">
                    <div class="session-status scheduled">
                        📅 Session scheduled: {{ class[6] }}
                        {% if class[13] and class[14] %}
                        <br><span style="font-size: 0.9em;">⏰ {{ class[13] }} - {{ class[14] }}</span>
                        {% endif %}
                    </div>
                </div>
                {% else %}
                <div style="margin-top: 10px;">
                    <div class="session-status not-scheduled">
                        ⏳ Session not yet scheduled
                    </div>
                </div>
                {% endif %}'''

content = content.replace(old_pattern4, new_pattern4)

# Write back
with open(r'c:\Users\AKASH A\OneDrive\Desktop\STUDYMATE Project\StudyMate Project v1\templates\home.html', 'w', encoding='utf-8') as f:
    f.write(content)

print("Successfully updated home.html to display session start and end times!")
