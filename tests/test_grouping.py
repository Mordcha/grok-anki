from aggregator.grouping import (
    UNTAGGED,
    collection_card_grouping_key,
    deck_card_grouping_key,
    grouping_key,
)


def test_longest_med_tag_wins():
    key = grouping_key(
        ["Med::TOP200", "Med::Endeavor::Cardiovascular::VascularDisease"],
        "PA::Endeavor::Cardio",
    )
    assert key == "Med::Endeavor::Cardiovascular::VascularDisease"


def test_gold_ug_longest():
    key = grouping_key(
        ["UG::Asia", "UG::Southeast_Asia", "UG::Sovereign_State"],
        "Ultimate Geography 🌎",
    )
    assert key == "UG::Sovereign_State"


def test_gold_linguistics():
    assert (
        grouping_key(["linguistics::japanese::common"], "Linguistics 🈷️::N5")
        == "linguistics::japanese::common"
    )


def test_cnc_prefix():
    assert grouping_key(["CNC::g/m-code::arc"], "CNC Machining") == "CNC::g/m-code::arc"


def test_space_separated_tags_string():
    assert grouping_key("Med::TOP200 Med::Endeavor::Cardiovascular", "PA") == (
        "Med::Endeavor::Cardiovascular"
    )


def test_medicine_not_merged_into_med():
    # Parallel mirror — not an allowlisted prefix; fall back to deck root.
    assert grouping_key(["medicine::cardio"], "PA::Radiology::Chest") == "PA"


def test_flat_bb_tags_use_deck_root():
    assert grouping_key(["B&B", "ACE_foo"], "PA::Radiology::Chest") == "PA"


def test_no_allowlisted_tag_deck_without_separator():
    assert grouping_key([], "Takoboto (orphan)") == "Takoboto (orphan)"


def test_empty_tags_and_deck_untagged():
    assert grouping_key([], "") == UNTAGGED
    assert grouping_key(None, None) == UNTAGGED


def test_med_without_hierarchy_does_not_match_prefix():
    assert grouping_key(["Med"], "PA::x") == "PA"


def test_cross_prefix_longest_wins():
    key = grouping_key(
        ["UG::Asia", "Med::Endeavor::Cardiovascular"],
        "PA",
    )
    assert key == "Med::Endeavor::Cardiovascular"


def test_grok_smoke_is_not_schema_key():
    # Bot plumbing tag is flat and not a weakness unit.
    assert grouping_key(["grok-smoke"], "GrokTutor::_smoke") == "GrokTutor"


def test_same_length_tie_is_lexicographic():
    key = grouping_key(["UG::abcdef", "UG::ghijkl"], "x")
    assert key == "UG::ghijkl"


def test_deck_card_grouping_uses_any_hierarchical_tag():
    assert (
        deck_card_grouping_key(["linguistics::japanese::common"], "Japanese Takoboto N2")
        == "linguistics::japanese::common"
    )
    assert (
        deck_card_grouping_key(["medicine::cardio"], "PA::x") == "medicine::cardio"
    )
    assert deck_card_grouping_key(["grok-smoke"], "GrokTutor::_smoke") == "GrokTutor::_smoke"
    assert deck_card_grouping_key([], "Japanese Takoboto N2") == "Japanese Takoboto N2"
    assert deck_card_grouping_key([], "") == UNTAGGED


def test_collection_card_grouping_schema_then_full_deck_path():
    assert (
        collection_card_grouping_key(["Med::TOP200"], "PA::Radiology::Chest")
        == "Med::TOP200"
    )
    assert collection_card_grouping_key([], "Japanese::N2::ch1") == "Japanese::N2::ch1"
    assert grouping_key([], "Japanese::N2::ch1") == "Japanese"
    assert collection_card_grouping_key(["medicine::cardio"], "PA::x") == "PA::x"
    assert collection_card_grouping_key([], "") == UNTAGGED
