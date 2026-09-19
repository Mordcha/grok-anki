from aggregator.grouping import (
    UNTAGGED,
    collection_card_grouping_key,
    compact_cluster_label,
    compact_labels,
    deck_card_grouping_key,
    display_cluster_label,
    grouping_key,
    leaf_deck_label,
    shared_label_prefix,
    strip_shared_label_prefix,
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


def test_leaf_deck_label_last_segment_only():
    long_path = (
        "Linguistics 月::Japanese あ::Vocabulary N#::"
        "Takoboto Vocabulary N1 (advanced)::Takoboto Vocabulary N2 (almost there)"
    )
    assert leaf_deck_label(long_path) == "Takoboto Vocabulary N2 (almost there)"
    assert leaf_deck_label("PA::Radiology") == "Radiology"
    assert leaf_deck_label("PA") == "PA"
    assert leaf_deck_label("") == ""
    assert leaf_deck_label(None) == ""


def test_display_cluster_label_keeps_schema_tags():
    assert display_cluster_label("Med::TOP200") == "Med::TOP200"
    assert display_cluster_label("Med::Endeavor::Cardiovascular") == (
        "Med::Endeavor::Cardiovascular"
    )
    assert display_cluster_label("UG::Asia") == "UG::Asia"
    assert display_cluster_label("linguistics::japanese::common") == (
        "linguistics::japanese::common"
    )
    assert display_cluster_label("CNC::g/m-code::arc") == "CNC::g/m-code::arc"
    assert (
        display_cluster_label("Japanese::N2::ch1") == "ch1"
    )
    assert display_cluster_label("GrokTutor::_smoke") == "_smoke"


def test_strip_shared_and_known_tag_prefix():
    pair = [
        "Med::Endeavor::Cardiovascular",
        "Med::Endeavor::Pulmonary",
    ]
    assert shared_label_prefix(pair) == "Med::Endeavor::"
    assert strip_shared_label_prefix(pair) == ["Cardiovascular", "Pulmonary"]
    assert compact_labels(pair) == ["Cardiovascular", "Pulmonary"]
    mixed = [
        "Med::Endeavor::Cardiovascular",
        "Med::TOP200",
    ]
    # Shared head is only Med::; short schema tag stays intact.
    stripped = strip_shared_label_prefix(mixed)
    assert "Med::TOP200" in stripped
    assert compact_labels(mixed) == ["Cardiovascular", "Med::TOP200"]
    assert compact_labels(["Med::TOP200"]) == ["Med::TOP200"]
    assert compact_cluster_label(
        "Med::Endeavor::Cardiovascular",
        siblings=["Med::Endeavor::Pulmonary"],
    ) == "Cardiovascular"
    # Empty-after-strip is refused.
    assert "" not in compact_labels(["Med::TOP200", "Med::Endeavor::Cardiovascular"])


def test_collection_card_grouping_schema_then_full_deck_path():
    assert (
        collection_card_grouping_key(["Med::TOP200"], "PA::Radiology::Chest")
        == "Med::TOP200"
    )
    assert collection_card_grouping_key([], "Japanese::N2::ch1") == "Japanese::N2::ch1"
    assert grouping_key([], "Japanese::N2::ch1") == "Japanese"
    assert collection_card_grouping_key(["medicine::cardio"], "PA::x") == "PA::x"
    assert collection_card_grouping_key([], "") == UNTAGGED
