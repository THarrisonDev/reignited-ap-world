"""Generation smoke tests for the Spyro Reignited Trilogy world.

Runs real Archipelago generation (Fill, reachability, beatability) for each game
alone and all three together, and pins the slot-data contract the client mod
resolves names and options against. Run from an Archipelago checkout with this
world placed at worlds/reignited:

    python -m pytest worlds/reignited/test
"""
import inspect
import unittest
from argparse import Namespace
from typing import Set

from BaseClasses import (
    CollectionState,
    ItemClassification,
    LocationProgressType,
    MultiWorld,
)
from Fill import distribute_items_restrictive
from test.bases import WorldTestBase
from test.general import gen_steps
from worlds import AutoWorld
from worlds.AutoWorld import call_all
from worlds.generic.Rules import exclusion_rules
from worlds.reignited import SpyroReignitedWorld

EXCLUDED_FLIGHT_SPEEDWAY_LOCATIONS = frozenset({
    "Spyro 1: Sunny Flight Complete",
    "Spyro 1: Night Flight Complete",
    "Spyro 1: Crystal Flight Complete",
    "Spyro 1: Wild Flight Complete",
    "Spyro 1: Icy Flight Complete",
    "Spyro 2: Ocean Speedway: Follow Hunter",
    "Spyro 2: Ocean Speedway: Under 1:10 (Skill Point)",
    "Spyro 2: Icy Speedway: Parasail through Rings",
    "Spyro 2: Icy Speedway: Under 1:15 (Skill Point)",
    "Spyro 2: Metro Speedway: Grab the Loot",
    "Spyro 2: Metro Speedway: Under 1:15 (Skill Point)",
    "Spyro 2: Canyon Speedway: Shoot down balloons",
    "Spyro 2: Canyon Speedway: Under 1:10 (Skill Point)",
    "Spyro 3: Mushroom Speedway: Sabina",
    "Spyro 3: Mushroom Speedway: John",
    "Spyro 3: Mushroom Speedway: Tater",
    "Spyro 3: Country Speedway: Gavin",
    "Spyro 3: Country Speedway: Shemp",
    "Spyro 3: Country Speedway: Roberto",
    "Spyro 3: Honey Speedway: Chris",
    "Spyro 3: Honey Speedway: Henri",
    "Spyro 3: Honey Speedway: Nori",
    "Spyro 3: Harbor Speedway: Kobe",
    "Spyro 3: Harbor Speedway: Sara",
    "Spyro 3: Harbor Speedway: Jessie",
})


def ut_regen_world(game: str, slot_data: dict):
    """Build a world the way Universal Tracker does on connect: default options
    plus the seed's slot data, with no YAML."""
    multiworld = MultiWorld(1)
    multiworld.game[1] = game
    multiworld.player_name = {1: "Tester"}
    multiworld.set_seed()
    multiworld.generation_is_fake = True
    multiworld.re_gen_passthrough = {game: slot_data}
    args = Namespace()
    world_type = AutoWorld.AutoWorldRegister.world_types[game]
    for name, option in world_type.options_dataclass.type_hints.items():
        setattr(args, name, {1: option.from_any(option.default)})
    multiworld.set_options(args)
    multiworld.state = CollectionState(multiworld)
    world = multiworld.worlds[1]
    for step in gen_steps:
        call_all(multiworld, step)
    return world


class SRTTestBase(WorldTestBase):
    """One Spyro Reignited Trilogy world under the options each subclass sets."""

    game = "Spyro Reignited Trilogy"

    def assert_slot_data_contract(self, games: Set[str]) -> None:
        """Pin the top-level slot-data shape the client depends on."""
        sd = self.world.fill_slot_data()
        self.assertEqual(set(sd["included_games"]), games)
        self.assertTrue(set(sd["required_games"]) <= games)
        self.assertEqual(set(sd["games"]), games)
        for key in ("death_link", "open_world", "guidebook_fast_travel",
                    "exclude_flight_and_speedways",
                    "enable_filler_extra_lives",
                    "enable_filler_color_change", "enable_trap_damage"):
            self.assertIn(key, sd["options"])
        name_to_id = self.world.location_name_to_id
        self.assertTrue(sd["locationNameToId"], "slot data carries no locations")
        for name, address in sd["locationNameToId"].items():
            self.assertEqual(name_to_id.get(name), address, f"{name} id mismatch")
            self.assertIsInstance(address, int)
        for key in games:
            for field in ("options", "level_keys", "level_homeworlds", "goal_location"):
                self.assertIn(field, sd["games"][key], f"{key} slot data lacks {field}")
            self.assertIn(
                "guidebook_fast_travel", sd["games"][key]["options"],
                f"{key} options lack guidebook_fast_travel")
        ids = list(name_to_id.values())
        self.assertEqual(len(ids), len(set(ids)), "duplicate location ids in the slot")

    def assert_fast_travel_slot_data(self, sd, expected, games=("spyro1", "spyro2", "spyro3")):
        """Assert the effective fast-travel flag appears at top level and per game."""
        self.assertEqual(sd["options"]["guidebook_fast_travel"], expected)
        for game in games:
            with self.subTest(game=game):
                self.assertEqual(
                    sd["games"][game]["options"]["guidebook_fast_travel"], expected
                )


class TestSpyro1Only(SRTTestBase):
    options = {"included_games": ["Spyro 1"]}

    def test_slot_data(self) -> None:
        self.assert_slot_data_contract({"spyro1"})
        # Spyro 1 alone carries the balloonist gates the mod re-tunes.
        sd = self.world.fill_slot_data()
        self.assertIn("gate_requirements", sd["games"]["spyro1"])


class TestSpyro1AllDragonsGoal(TestSpyro1Only):
    """All Dragons must report a goal location so the slot can finish at all
    (the 80-dragon count is enforced at generation, not by the client)."""

    options = {"included_games": ["Spyro 1"], "spyro1_goal": "all_dragons"}

    def test_goal_location_is_reportable(self) -> None:
        sd = self.world.fill_slot_data()
        goal_location = sd["games"]["spyro1"]["goal_location"]
        self.assertTrue(goal_location, "all_dragons slot emits no goal location")
        self.assertEqual(
            goal_location,
            self.world.location_name_to_id["Spyro 1: Gnasty Gnorc Defeated"],
        )


class TestSpyro2Only(SRTTestBase):
    options = {"included_games": ["Spyro 2"], "spyro2_goal": "Ripto"}

    def test_slot_data(self) -> None:
        self.assert_slot_data_contract({"spyro2"})


class TestSpyro3Only(SRTTestBase):
    options = {"included_games": ["Spyro 3"], "spyro3_goal": "Sorceress"}

    def test_slot_data(self) -> None:
        self.assert_slot_data_contract({"spyro3"})


class TestAllGames(SRTTestBase):
    options = {
        "included_games": ["Spyro 1", "Spyro 2", "Spyro 3"],
        "spyro2_goal": "Ripto",
        "spyro3_goal": "Sorceress",
    }

    def test_slot_data(self) -> None:
        self.assert_slot_data_contract({"spyro1", "spyro2", "spyro3"})
        sd = self.world.fill_slot_data()
        self.assertEqual(set(sd["required_games"]), {"spyro1", "spyro2", "spyro3"})

    def test_shuffle_options_are_ints(self) -> None:
        """The mod reads these as ordinals; a string would silently disarm it."""
        games = self.world.fill_slot_data()["games"]
        self.assertIsInstance(games["spyro1"]["options"]["dragon_shuffle"], int)
        self.assertIsInstance(games["spyro2"]["options"]["orb_shuffle"], int)
        self.assertIsInstance(games["spyro3"]["options"]["egg_shuffle"], int)


class TestShuffledGates(SRTTestBase):
    """spyro1_balloonist_gates = shuffled re-rolls each balloonist between its
    vanilla number and the most of that collectible obtainable before it."""

    options = {"included_games": ["Spyro 1"], "spyro1_balloonist_gates": "shuffled"}

    VANILLA = {
        "Peace Keepers": 10,
        "Magic Crafters": 1200,
        "Beast Makers": 5,
        "Dream Weavers": 50,
        "Gnorc Gnexus": 6000,
    }
    CEILING = {
        "Peace Keepers": ("dragons", 16),
        "Magic Crafters": ("gems", 3000),
        "Beast Makers": ("eggs", 12),
        "Dream Weavers": ("dragons", 58),
        "Gnorc Gnexus": ("gems", 10500),
    }

    def test_requirements_stay_between_vanilla_and_ceiling(self) -> None:
        gates = self.world.fill_slot_data()["games"]["spyro1"]["gate_requirements"]
        for homeworld, (kind, ceiling) in self.CEILING.items():
            with self.subTest(homeworld=homeworld):
                req = gates[homeworld]
                self.assertEqual(req["type"], kind)
                self.assertGreaterEqual(req["needed"], self.VANILLA[homeworld])
                self.assertLessEqual(req["needed"], ceiling)

    def test_ceilings_are_the_obtainable_maximum(self) -> None:
        """Pin the derived ceiling per gate (independent of any roll)."""
        spyro1 = next(game for game in self.world.games if game.key == "spyro1")
        ceilings = spyro1._gate_ceilings()
        for homeworld, (_kind, ceiling) in self.CEILING.items():
            with self.subTest(homeworld=homeworld):
                self.assertEqual(ceilings[homeworld], ceiling)

    def test_shuffled_gates_fill_across_seeds(self) -> None:
        """Real Fill per seed: a raised gate must still leave a solvable seed."""
        for seed in range(1, 6):
            with self.subTest(seed=seed):
                self.world_setup(seed=seed)
                self.test_fill()


class TestShuffledGatesWithLocks(TestShuffledGates):
    """The ceiling counts every earlier level, but level locks turn those levels
    into key items, so the combination must still fill."""

    options = {
        "included_games": ["Spyro 1"],
        "spyro1_balloonist_gates": "shuffled",
        "spyro1_level_locks": True,
    }


class TestExtraLivesDisabled(SRTTestBase):
    """With Extra Lives off but colour change on, no Extra Life may reach the pool."""

    options = {
        "included_games": ["Spyro 1"],
        "enable_filler_extra_lives": False,
        "enable_filler_color_change": True,
    }

    def test_no_extra_lives_in_pool(self) -> None:
        pool = [item.name for item in self.multiworld.itempool]
        self.assertNotIn("Extra Life", pool)
        self.assertIn("Turn Spyro Red", pool)


class TestAllFillersDisabled(SRTTestBase):
    """Every filler and trap off must still leave something to fill the pool."""

    options = {
        "included_games": ["Spyro 1"],
        "enable_filler_extra_lives": False,
        "enable_filler_color_change": False,
        "enable_trap_damage": False,
    }

    def test_fallback_filler_used(self) -> None:
        pool = [item.name for item in self.multiworld.itempool]
        self.assertIn("Extra Life", pool)
        self.assertNotIn("Damage Trap", pool)


class TestUTRegen(SRTTestBase):
    """Universal Tracker regenerates this slot from its slot data alone, so the
    regenerated options, locations and balloonist gates must match the seed."""

    options = {
        "included_games": ["Spyro 1", "Spyro 2"],
        "spyro2_goal": "Ripto",
        "spyro1_balloonist_gates": "shuffled",
        "spyro1_level_locks": True,
    }

    def test_regen_from_slot_data(self) -> None:
        seed_slot_data = self.world.fill_slot_data()
        regen_slot_data = ut_regen_world(self.game, seed_slot_data).fill_slot_data()

        self.assertEqual(
            regen_slot_data["included_games"], seed_slot_data["included_games"]
        )
        self.assertEqual(
            regen_slot_data["required_games"], seed_slot_data["required_games"]
        )
        self.assertEqual(set(regen_slot_data["games"]), set(seed_slot_data["games"]))
        self.assertEqual(
            set(regen_slot_data["locationNameToId"].items()),
            set(seed_slot_data["locationNameToId"].items()),
        )
        self.assertEqual(
            regen_slot_data["games"]["spyro1"]["gate_requirements"],
            seed_slot_data["games"]["spyro1"]["gate_requirements"],
        )
        for key in seed_slot_data["games"]:
            with self.subTest(game=key):
                self.assertEqual(
                    regen_slot_data["games"][key]["options"],
                    seed_slot_data["games"][key]["options"],
                )
        seed_slot_data.pop("seed")
        regen_slot_data.pop("seed")
        self.assertEqual(regen_slot_data, seed_slot_data)

    def test_legacy_seed_keeps_guidebook_fast_travel(self) -> None:
        """A pre-option seed's slot data lacks the key; regenerating it must keep
        the Guide Book key travel that seed was generated with."""
        seed_slot_data = self.world.fill_slot_data()
        seed_slot_data["options"].pop("guidebook_fast_travel")
        for game in seed_slot_data["games"].values():
            game["options"].pop("guidebook_fast_travel")
        regen = ut_regen_world(self.game, seed_slot_data)
        self.assertTrue(regen.options.guidebook_fast_travel.value)
        s1 = next(game for game in regen.games if game.key == "spyro1")
        self.assertTrue(s1.guidebook_fast_travel)
        self.assertGreater(len(s1.guide_book_hubs), 0)


class TestOpenWorldSlotData(SRTTestBase):
    """Open World frees hub travel; the client marks homeworlds visited."""

    options = {
        "included_games": ["Spyro 1", "Spyro 2", "Spyro 3"],
        "spyro2_goal": "Ripto",
        "spyro3_goal": "Sorceress",
        "open_world": True,
    }

    def test_slot_data_marks_open_world(self) -> None:
        sd = self.world.fill_slot_data()
        self.assertEqual(sd["options"]["open_world"], 1)
        self.assert_fast_travel_slot_data(sd, 1)
        for game in ("spyro1", "spyro2", "spyro3"):
            with self.subTest(game=game):
                self.assertEqual(sd["games"][game]["options"]["open_world"], 1)
                self.assertNotIn("open_world_regions", sd["games"][game])

    def test_only_the_homeworld_chain_is_waived(self) -> None:
        spyro2 = next(game for game in self.world.games if game.key == "spyro2")
        self.assertNotIn("bosses", spyro2.gates.gates["Autumn Plains"])
        self.assertNotIn("bosses", spyro2.gates.gates["Winter Tundra"])
        # Boss arenas and levels keep everything they had.
        self.assertIn("talismans", spyro2.gates.gates["Crush's Dungeon"])
        self.assertIn("orbs", spyro2.gates.gates["Gulp's Overlook"])
        self.assertIn("orbs", spyro2.gates.gates["Ocean Speedway"])
        self.assertIn("payments", spyro2.gates.gates["Zephyr"])
        spyro3 = next(game for game in self.world.games if game.key == "spyro3")
        for hub in ("Midday Gardens", "Evening Lake", "Midnight Mountain"):
            with self.subTest(hub=hub):
                self.assertNotIn("bosses", spyro3.gates.gates[hub])
        for level, keys in (
            ("Molten Crater", ("eggs",)),
            ("Buzz's Dungeon", ("levels", "payments")),
            ("Sorceress Lair", ("eggs",)),
            ("Super Bonus Round", ("eggs", "gems", "levels")),
        ):
            with self.subTest(level=level):
                for key in keys:
                    self.assertIn(key, spyro3.gates.gates[level])

    def test_regenerated_slot_matches(self) -> None:
        """Universal Tracker regenerates an Open World slot from slot data alone."""
        seed = self.world.fill_slot_data()
        regen = ut_regen_world(self.game, seed).fill_slot_data()
        seed.pop("seed")
        regen.pop("seed")
        self.assertEqual(regen, seed)

    def test_egg_gates_survive_the_waiver(self) -> None:
        """The mod needs the vanilla egg numbers for the egg-gate lever."""
        sd = self.world.fill_slot_data()["games"]["spyro3"]
        self.assertEqual(sd["egg_gates"]["Molten Crater"], 10)
        self.assertEqual(sd["egg_gates"]["Sorceress Lair"], 100)


class TestOpenWorldImpliesGuidebookFastTravel(SRTTestBase):
    """Open World turns Guide Book fast travel on even when its toggle is off."""

    options = {
        "included_games": ["Spyro 1", "Spyro 2", "Spyro 3"],
        "spyro2_goal": "Ripto",
        "spyro3_goal": "Sorceress",
        "open_world": True,
        "guidebook_fast_travel": False,
    }

    def test_open_world_emits_fast_travel_on(self) -> None:
        sd = self.world.fill_slot_data()
        self.assert_fast_travel_slot_data(sd, 1)


class TestOpenWorldSpyro1(SRTTestBase):
    options = {"included_games": ["Spyro 1"], "open_world": True}

    def test_every_homeworld_reachable_at_start(self) -> None:
        for homeworld in ("Peace Keepers", "Magic Crafters", "Beast Makers",
                          "Dream Weavers", "Gnorc Gnexus"):
            with self.subTest(homeworld=homeworld):
                self.assertTrue(
                    self.can_reach_region(f"Spyro 1: {homeworld}"),
                    f"{homeworld} still needs a balloonist requirement",
                )


class TestClosedWorldSpyro1(SRTTestBase):
    """Control: without the option the balloonists still gate the homeworlds."""

    options = {"included_games": ["Spyro 1"]}

    def test_balloonist_still_gates_peace_keepers(self) -> None:
        self.assertFalse(self.can_reach_region("Spyro 1: Peace Keepers"))


class TestOpenWorldSpyro2(SRTTestBase):
    options = {"included_games": ["Spyro 2"], "spyro2_goal": "Ripto",
               "open_world": True}

    def test_homeworlds_reachable_but_arenas_keep_their_counts(self) -> None:
        self.assertTrue(self.can_reach_region("Spyro 2: Autumn Plains"))
        self.assertTrue(self.can_reach_region("Spyro 2: Winter Tundra"))
        # Crush's Dungeon keeps Swim + its talisman count; with Swim held the
        # Summer Forest talismans become obtainable, which is the vanilla rule.
        self.assertFalse(self.can_reach_region("Spyro 2: Crush's Dungeon"))
        self.collect(self.world.create_item("Spyro 2: Swim Ability"))
        self.assertTrue(self.can_reach_region("Spyro 2: Crush's Dungeon"))


class TestOpenWorldSpyro3(SRTTestBase):
    options = {"included_games": ["Spyro 3"], "spyro3_goal": "Sorceress",
               "open_world": True}

    def test_homeworlds_reachable_but_levels_keep_their_gates(self) -> None:
        for hub in ("Midday Gardens", "Evening Lake", "Midnight Mountain"):
            with self.subTest(hub=hub):
                self.assertTrue(self.can_reach_region(f"Spyro 3: {hub}"))
        self.assertFalse(self.can_reach_region("Spyro 3: Molten Crater"))
        self.assertFalse(self.can_reach_region("Spyro 3: Buzz's Dungeon"))
        self.assertFalse(self.can_reach_region("Spyro 3: Super Bonus Round"))


class TestOpenWorldWithLevelLocks(SRTTestBase):
    """Open World frees hubs; Level Locks gate the level portals. They combine."""

    options = {"included_games": ["Spyro 1"], "open_world": True,
               "spyro1_level_locks": True}

    def test_both_options_generate_and_fill(self) -> None:
        sd = self.world.fill_slot_data()
        self.assertEqual(sd["options"]["open_world"], 1)
        self.assertEqual(sd["games"]["spyro1"]["options"]["level_locks"], 1)
        self.assert_fast_travel_slot_data(sd, 1, ("spyro1",))
        self.assertGreater(len(sd["games"]["spyro1"]["level_keys"]), 0)


class TestGuideBookSpyro1(SRTTestBase):
    """With Guide Book fast travel on, one Spyro 1 level key opens its homeworld
    through the Guide Book (the in-game jump checks only CanLoadLevel)."""

    options = {"included_games": ["Spyro 1"], "spyro1_level_locks": True,
               "guidebook_fast_travel": True}

    def test_slot_data_emits_fast_travel(self) -> None:
        sd = self.world.fill_slot_data()
        self.assert_fast_travel_slot_data(sd, 1, ("spyro1",))

    def test_no_key_leaves_gnorc_gnexus_closed(self) -> None:
        self.assertFalse(self.can_reach_region("Spyro 1: Gnorc Gnexus"))

    def test_key_opens_gnorc_gnexus(self) -> None:
        self.assertFalse(self.can_reach_region("Spyro 1: Gnorc Gnexus"))
        self.collect(self.world.create_item("Spyro 1: Twilight Harbor Key"))
        self.assertTrue(self.can_reach_region("Spyro 1: Gnorc Gnexus"))
        self.assertTrue(
            self.can_reach_location("Spyro 1: Gnorc Gnexus: Free Delbin")
        )


class TestGuideBookFastTravelOffSpyro1(SRTTestBase):
    """Default off: Level Locks keys only lock level portals; homeworlds keep
    their vanilla balloonist gates, so a key cannot open Gnorc Gnexus."""

    options = {"included_games": ["Spyro 1"], "spyro1_level_locks": True}

    def test_slot_data_emits_off(self) -> None:
        sd = self.world.fill_slot_data()
        self.assert_fast_travel_slot_data(sd, 0, ("spyro1",))

    def test_key_does_not_open_gnorc_gnexus(self) -> None:
        self.assertFalse(self.can_reach_region("Spyro 1: Gnorc Gnexus"))
        self.collect(self.world.create_item("Spyro 1: Twilight Harbor Key"))
        self.assertFalse(self.can_reach_region("Spyro 1: Gnorc Gnexus"))


class TestGuideBookSpyro2(SRTTestBase):
    options = {"included_games": ["Spyro 2"], "spyro2_goal": "Ripto",
               "spyro2_level_locks": True, "guidebook_fast_travel": True}

    def test_no_key_leaves_winter_tundra_closed(self) -> None:
        self.assertFalse(self.can_reach_region("Spyro 2: Winter Tundra"))

    def test_key_opens_winter_tundra_but_not_its_levels(self) -> None:
        self.assertFalse(self.can_reach_region("Spyro 2: Winter Tundra"))
        self.collect(self.world.create_item("Spyro 2: Cloud Temples Key"))
        self.assertTrue(self.can_reach_region("Spyro 2: Winter Tundra"))
        self.assertTrue(
            self.can_reach_location("Spyro 2: Winter Tundra: 25% Gems")
        )
        # Cloud Temples keeps its 15-orb door.
        self.assertFalse(self.can_reach_region("Spyro 2: Cloud Temples"))


class TestGuideBookFastTravelOffSpyro2(SRTTestBase):
    """Default off: a Spyro 2 key cannot bypass the boss/talisman homeworld
    chain."""

    options = {"included_games": ["Spyro 2"], "spyro2_goal": "Ripto",
               "spyro2_level_locks": True}

    def test_slot_data_emits_off(self) -> None:
        sd = self.world.fill_slot_data()
        self.assert_fast_travel_slot_data(sd, 0, ("spyro2",))

    def test_key_does_not_open_winter_tundra(self) -> None:
        self.assertFalse(self.can_reach_region("Spyro 2: Winter Tundra"))
        self.collect(self.world.create_item("Spyro 2: Cloud Temples Key"))
        self.assertFalse(self.can_reach_region("Spyro 2: Winter Tundra"))


class TestGuideBookSpyro3(SRTTestBase):
    options = {"included_games": ["Spyro 3"], "spyro3_goal": "Sorceress",
               "spyro3_level_locks": True, "guidebook_fast_travel": True}

    def test_no_key_leaves_midnight_mountain_closed(self) -> None:
        self.assertFalse(self.can_reach_region("Spyro 3: Midnight Mountain"))

    def test_key_opens_midnight_mountain(self) -> None:
        self.assertFalse(self.can_reach_region("Spyro 3: Midnight Mountain"))
        self.collect(self.world.create_item("Spyro 3: Desert Ruins Key"))
        self.assertTrue(self.can_reach_region("Spyro 3: Midnight Mountain"))
        self.assertTrue(
            self.can_reach_location("Spyro 3: Midnight Mountain: 25% Gems")
        )
        # Dino Mines still needs its own key.
        self.assertFalse(self.can_reach_region("Spyro 3: Dino Mines"))

    def test_key_does_not_open_an_egg_gated_level(self) -> None:
        """A key opens the level portal only; the egg door still gates the level."""
        self.assertFalse(self.can_reach_region("Spyro 3: Dino Mines"))
        self.collect(self.world.create_item("Spyro 3: Desert Ruins Key"))
        self.collect(self.world.create_item("Spyro 3: Dino Mines Key"))
        self.assertTrue(self.can_reach_region("Spyro 3: Midnight Mountain"))
        # Dino Mines keeps its 80-egg door.
        self.assertFalse(self.can_reach_region("Spyro 3: Dino Mines"))
        # Sorceress Lair keeps its 100-egg door.
        self.collect(self.world.create_item("Spyro 3: Sorceress Lair Key"))
        self.assertFalse(self.can_reach_region("Spyro 3: Sorceress Lair"))

    def test_required_eggs_open_the_gated_levels(self) -> None:
        """With both keys held, the Dragon Egg items open each egg door."""
        self.collect([
            self.world.create_item("Spyro 3: Desert Ruins Key"),
            self.world.create_item("Spyro 3: Dino Mines Key"),
            self.world.create_item("Spyro 3: Sorceress Lair Key"),
        ])
        self.collect([self.world.create_item("Spyro 3: Dragon Egg")
                      for _ in range(79)])
        self.assertFalse(self.can_reach_region("Spyro 3: Dino Mines"))
        self.collect(self.world.create_item("Spyro 3: Dragon Egg"))
        self.assertTrue(self.can_reach_region("Spyro 3: Dino Mines"))
        self.assertFalse(self.can_reach_region("Spyro 3: Sorceress Lair"))
        self.collect([self.world.create_item("Spyro 3: Dragon Egg")
                      for _ in range(20)])
        self.assertTrue(self.can_reach_region("Spyro 3: Sorceress Lair"))


class TestGuideBookFastTravelOffSpyro3(SRTTestBase):
    """Default off: a Spyro 3 key cannot bypass the boss-chain homeworld gate."""

    options = {"included_games": ["Spyro 3"], "spyro3_goal": "Sorceress",
               "spyro3_level_locks": True}

    def test_slot_data_emits_off(self) -> None:
        sd = self.world.fill_slot_data()
        self.assert_fast_travel_slot_data(sd, 0, ("spyro3",))

    def test_key_does_not_open_midnight_mountain(self) -> None:
        self.assertFalse(self.can_reach_region("Spyro 3: Midnight Mountain"))
        self.collect(self.world.create_item("Spyro 3: Desert Ruins Key"))
        self.assertFalse(self.can_reach_region("Spyro 3: Midnight Mountain"))


class TestEggClassificationWithKeys(SRTTestBase):
    """Level Locks adds keys, but egg doors still gate locked levels, so eggs
    stay progression."""

    options = {"included_games": ["Spyro 3"], "spyro3_goal": "Sorceress",
               "spyro3_level_locks": True}

    def test_eggs_are_progression(self) -> None:
        egg = self.world.create_item("Spyro 3: Dragon Egg")
        self.assertTrue(egg.classification & ItemClassification.progression)


class TestEggClassificationWithoutKeys(SRTTestBase):
    """Control: without Level Locks the egg doors still gate the levels."""

    options = {"included_games": ["Spyro 3"], "spyro3_goal": "Sorceress"}

    def test_eggs_are_progression(self) -> None:
        egg = self.world.create_item("Spyro 3: Dragon Egg")
        self.assertTrue(egg.classification & ItemClassification.progression)


class TestLevelHomeworldsSlotData(SRTTestBase):
    """level_homeworlds pairs every level key with its homeworld for the mod."""

    options = {
        "included_games": ["Spyro 1", "Spyro 2", "Spyro 3"],
        "spyro2_goal": "Ripto",
        "spyro3_goal": "Sorceress",
        "spyro1_level_locks": True,
        "spyro2_level_locks": True,
        "spyro3_level_locks": True,
    }

    def test_homeworlds_match_the_level_keys(self) -> None:
        games = self.world.fill_slot_data()["games"]
        for key in ("spyro1", "spyro2", "spyro3"):
            with self.subTest(game=key):
                self.assertTrue(games[key]["level_keys"])
                self.assertEqual(
                    set(games[key]["level_homeworlds"]),
                    set(games[key]["level_keys"]),
                )

    def test_homeworld_names(self) -> None:
        games = self.world.fill_slot_data()["games"]
        self.assertEqual(
            games["spyro1"]["level_homeworlds"]["Twilight Harbor"], "Gnorc Gnexus"
        )
        self.assertEqual(
            games["spyro2"]["level_homeworlds"]["Cloud Temples"], "Winter Tundra"
        )
        self.assertEqual(
            games["spyro3"]["level_homeworlds"]["Desert Ruins"], "Midnight Mountain"
        )


class TestLevelHomeworldsWithoutLocks(SRTTestBase):
    options = {
        "included_games": ["Spyro 1", "Spyro 2", "Spyro 3"],
        "spyro2_goal": "Ripto",
        "spyro3_goal": "Sorceress",
    }

    def test_both_maps_empty(self) -> None:
        games = self.world.fill_slot_data()["games"]
        for key in ("spyro1", "spyro2", "spyro3"):
            with self.subTest(game=key):
                self.assertEqual(games[key]["level_keys"], {})
                self.assertEqual(games[key]["level_homeworlds"], {})


class TestExcludeFlightAndSpeedways(SRTTestBase):
    """The one-flag shortcut excludes every flight and speedway check."""

    options = {
        "included_games": ["Spyro 1", "Spyro 2", "Spyro 3"],
        "spyro2_goal": "Ripto",
        "spyro3_goal": "Sorceress",
        "exclude_flight_and_speedways": True,
    }

    def test_excluded_locations_match_expected_set(self) -> None:
        self.assertEqual(
            self.world.options.exclude_locations.value,
            set(EXCLUDED_FLIGHT_SPEEDWAY_LOCATIONS),
        )

    def test_every_location_is_marked_excluded(self) -> None:
        exclusion_rules(
            self.multiworld, self.player,
            self.world.options.exclude_locations.value,
        )
        for name in sorted(EXCLUDED_FLIGHT_SPEEDWAY_LOCATIONS):
            with self.subTest(location=name):
                location = self.multiworld.get_location(name, self.player)
                self.assertEqual(
                    location.progress_type, LocationProgressType.EXCLUDED
                )

    def test_excluded_locations_hold_no_important_items(self) -> None:
        exclusion_rules(
            self.multiworld, self.player,
            self.world.options.exclude_locations.value,
        )
        distribute_items_restrictive(self.multiworld)
        for name in sorted(EXCLUDED_FLIGHT_SPEEDWAY_LOCATIONS):
            with self.subTest(location=name):
                item = self.multiworld.get_location(name, self.player).item
                self.assertIsNotNone(item)
                self.assertFalse(
                    item.classification
                    & (ItemClassification.progression | ItemClassification.useful),
                    f"{name} holds {item.name}",
                )


class TestExcludeFlightAndSpeedwaysOff(SRTTestBase):
    """Control: the default off option leaves flight and speedway checks open."""

    options = {
        "included_games": ["Spyro 1", "Spyro 2", "Spyro 3"],
        "spyro2_goal": "Ripto",
        "spyro3_goal": "Sorceress",
        "exclude_flight_and_speedways": False,
    }

    def test_locations_are_not_excluded(self) -> None:
        self.assertEqual(
            self.world.options.exclude_locations.value
            & EXCLUDED_FLIGHT_SPEEDWAY_LOCATIONS,
            set(),
        )
        exclusion_rules(
            self.multiworld, self.player,
            self.world.options.exclude_locations.value,
        )
        for name in sorted(EXCLUDED_FLIGHT_SPEEDWAY_LOCATIONS):
            with self.subTest(location=name):
                location = self.multiworld.get_location(name, self.player)
                self.assertNotEqual(
                    location.progress_type, LocationProgressType.EXCLUDED
                )


class TestExcludeFlightAndSpeedwaysKeepsExplicitExclusions(SRTTestBase):
    """The option unions with explicit exclusions and only touches included games."""

    options = {
        "included_games": ["Spyro 1"],
        "exclude_flight_and_speedways": True,
        "exclude_locations": ["Spyro 1: Artisans: Free Nestor"],
    }

    def test_explicit_entries_are_kept_and_unincluded_games_untouched(self) -> None:
        self.assertEqual(
            self.world.options.exclude_locations.value,
            {"Spyro 1: Artisans: Free Nestor"} | {
                name for name in EXCLUDED_FLIGHT_SPEEDWAY_LOCATIONS
                if name.startswith("Spyro 1: ")
            },
        )


class TestExcludeFlightAndSpeedwaysUTRegen(SRTTestBase):
    """Universal Tracker regen from slot data keeps the flag and exclusions."""

    options = {
        "included_games": ["Spyro 1", "Spyro 2", "Spyro 3"],
        "spyro2_goal": "Ripto",
        "spyro3_goal": "Sorceress",
        "exclude_flight_and_speedways": True,
    }

    def test_regen_from_slot_data(self) -> None:
        seed = self.world.fill_slot_data()
        self.assertEqual(seed["options"]["exclude_flight_and_speedways"], 1)
        regen_world = ut_regen_world(self.game, seed)
        self.assertTrue(regen_world.options.exclude_flight_and_speedways.value)
        self.assertEqual(
            regen_world.options.exclude_locations.value,
            set(EXCLUDED_FLIGHT_SPEEDWAY_LOCATIONS),
        )
        regen = regen_world.fill_slot_data()
        self.assertEqual(regen["options"]["exclude_flight_and_speedways"], 1)
        seed.pop("seed")
        regen.pop("seed")
        self.assertEqual(regen, seed)


class TestUTContract(unittest.TestCase):
    """The contract Universal Tracker checks before taking the regeneration path."""

    def test_regeneration_hooks(self) -> None:
        self.assertIs(SpyroReignitedWorld.ut_can_gen_without_yaml, True)
        self.assertIsInstance(
            inspect.getattr_static(SpyroReignitedWorld, "interpret_slot_data"),
            staticmethod,
        )


class TestGateEvalCache(unittest.TestCase):
    """Gate evaluation caches on the reachable region set, not just its size."""

    def test_same_region_count_with_different_regions_recomputes(self) -> None:
        from worlds.reignited.data import load
        from worlds.reignited.gates import Gates

        gates = Gates(load("spyro3"), 1)

        class State:
            prog_items = {1: {}}
            reachable_regions = {1: {"a"}}

        state = State()
        first = gates.evaluate(state)
        state.reachable_regions[1] = {"b"}
        self.assertIsNot(gates.evaluate(state), first)
