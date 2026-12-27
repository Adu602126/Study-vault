import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import database

topics = database.get_all_topics()
print(f"Total topics: {len(topics)}")
for t in topics:
    print(f"[{t.get('step_order')}] {t.get('topic_name')} | Realm: {t.get('realm')} | Defeated: {t.get('is_defeated')} | Img: {t.get('image_url')}")

card = database.get_active_user_card()
print(f"Active user card: {card.get('name')}, Progress: {card.get('progress')}, Stage: {card.get('stage')}")
