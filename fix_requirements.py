from pathlib import Path

root = Path(r'c:/Users/HP/Desktop/STUDYMATE Project/requirements.txt')
sub = Path(r'c:/Users/HP/Desktop/STUDYMATE Project/StudyMate Project v1/requirements.txt')
print('root exists', root.exists())
print('sub exists', sub.exists())
sub_text = sub.read_text(encoding='utf-16')
sub.write_text(sub_text, encoding='utf-8')
root.write_text('-r "StudyMate Project v1/requirements.txt"\n', encoding='utf-8')
print('done')
