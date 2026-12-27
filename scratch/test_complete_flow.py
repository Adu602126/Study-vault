import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import database

def test_everything():
    print("=== TEST 1: Topic Inventory ===")
    topics = database.get_all_topics()
    assert len(topics) == 41, f"Expected 41 topics, found {len(topics)}"
    print(f"Verified: {len(topics)} Boss Cards loaded.")
    for t in topics:
        clean_path = t["image_url"].lstrip("/")
        assert os.path.exists(clean_path), f"Card art not found: {clean_path}"
    print("Verified: All 41 Card Art files exist on disk.")

    print("\n=== TEST 2: Active User Card (Zero EXP, Pure Cards Count) ===")
    card = database.get_active_user_card()
    print(f"Hero Name: {card['name']}, Title: {card['title']}, Progress: {card['progress']}, Stage: {card['stage']}")
    assert card["name"] == "Hyper Caesar"
    assert card["progress"] == 0, f"Expected initial progress 0, got {card['progress']}"
    assert card["stage"] == 1

    print("\n=== TEST 3: Damage and Conquest Tracking ===")
    t1 = topics[0]
    t1_id = t1["id"]
    print(f"Dealing 500 damage to {t1['topic_name']} (HP: {t1['current_hp']})...")
    res = database.apply_monster_damage(t1_id, 500)
    assert res["is_defeated"] is True
    assert res["conquered_count"] == 1

    updated_card = database.get_active_user_card()
    assert updated_card["progress"] == 1, f"Expected progress 1, got {updated_card['progress']}"
    print(f"Hero progress updated to {updated_card['progress']} Conquered Card(s).")

    print("\n=== TEST 4: Reset Boss ===")
    reset_res = database.reset_monster_hp(t1_id)
    assert reset_res["is_defeated"] is False
    assert reset_res["conquered_count"] == 0

    reset_card = database.get_active_user_card()
    assert reset_card["progress"] == 0, f"Expected progress 0 after reset, got {reset_card['progress']}"
    print(f"Hero progress cleanly reset to {reset_card['progress']} Conquered Card(s).")

    print("\n=== TEST 5: Ascension Requirement Check ===")
    asc_res = database.ascend_user_card(card["card_id"])
    print(f"Ascension attempt: success={asc_res['success']}, msg={asc_res['message']}")
    assert asc_res["success"] is False
    assert "Requires 5 Conquered Cards" in asc_res["message"]

    print("\n=== TEST 6: Tactical Special Move ===")
    spec_res = database.use_hero_special_ability(card["card_id"], t1_id)
    assert spec_res["success"] is True
    print(f"Special move: {spec_res['message']}")
    # Reset again to ensure clean pristine initial state
    database.reset_monster_hp(t1_id)
    final_card = database.get_active_user_card()
    assert final_card["progress"] == 0
    print(f"Pristine state restored: Progress = {final_card['progress']}")

    print("\n>>> ALL TESTS PASSED SUCCESSFULLY! <<<")

if __name__ == "__main__":
    test_everything()
