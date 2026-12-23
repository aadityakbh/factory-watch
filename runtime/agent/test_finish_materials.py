import json
import os
import unittest
from pathlib import Path

from finish_materials import _RECIPES, finish_materials


class FinishMaterialsTests(unittest.TestCase):
    def test_recipe_snapshot_and_dependency_order(self):
        if not os.getenv("FACTORIO_RECIPES"):
            self.skipTest(
                "Set FACTORIO_RECIPES to the extracted 2.1.28 recipes.json for a local cross-check"
            )
        path = Path(os.environ["FACTORIO_RECIPES"])
        base = json.loads(path.read_text(encoding="utf-8"))
        visited = set()
        for product, (units, ingredients) in _RECIPES.items():
            with self.subTest(product=product):
                self.assertEqual({product: units}, base[product]["outputs"])
                self.assertEqual(ingredients, base[product]["inputs"])
                visited.add(product)
                self.assertFalse(visited.intersection(ingredients))
        self.assertEqual(
            set(finish_materials(1, 1)["inputs"]),
            {
                "iron-ore",
                "copper-ore",
                "stone",
                "coal",
                "water",
                "light-oil",
                "heavy-oil",
                "petroleum-gas",
            },
        )

    def test_defaults_and_silo_layer(self):
        p = finish_materials(0, 0)
        self.assertEqual(p["crafts"]["rocket-part"], 100)
        self.assertEqual(
            p["direct"]["rocket-part"],
            {
                "low-density-structure": 1000,
                "processing-unit": 1000,
                "rocket-fuel": 1000,
            },
        )
        self.assertEqual(p["targets"]["processing-unit"], 1200)
        self.assertEqual(p["targets"]["steel-plate"], 3200)
        self.assertEqual(p["targets"]["pipe"], 500)
        self.assertEqual(p["targets"]["productivity-module-3"], 0)
        self.assertEqual(p["crafts"]["concrete"], 100)
        self.assertEqual(p["inputs"]["light-oil"], 110000)
        self.assertEqual(p["inputs"]["iron-ore"], p["targets"]["iron-plate"] + 100)

    def test_modules_are_charged_even_with_an_existing_silo(self):
        p = finish_materials(0, 0, silo_needed=False, four_prod3=True)
        t = p["targets"]
        self.assertEqual(p["crafts"]["rocket-part"], 72)
        self.assertEqual(t["rocket-part"], 100)
        self.assertEqual(t["productivity-module-3"], 4)
        self.assertEqual(t["productivity-module-2"], 16)
        self.assertEqual(t["productivity-module"], 64)
        self.assertEqual(t["processing-unit"], 720 + 5 * (4 + 16))
        self.assertEqual(t["rocket-fuel"], 720)
        self.assertEqual(t["low-density-structure"], 720)
        for key in ("rocket-silo", "concrete", "electric-engine-unit", "accumulator"):
            self.assertEqual(t[key], 0)

    def test_round_once_after_pooling(self):
        p = finish_materials(4, 1)
        self.assertEqual(
            p["direct"]["production-science-pack"],
            {
                "rail": 60,
                "electric-furnace": 2,
                "productivity-module": 2,
            },
        )
        self.assertEqual(
            p["direct"]["utility-science-pack"],
            {
                "low-density-structure": 3,
                "processing-unit": 2,
                "flying-robot-frame": 1,
            },
        )
        self.assertEqual(p["crafts"]["iron-stick"], 15)
        self.assertEqual(p["surplus"]["production-science-pack"], 2)
        self.assertEqual(p["surplus"]["utility-science-pack"], 2)
        self.assertEqual(p["surplus"]["lubricant"], 5)
        # Science's two processors and two batteries together take 50 acid.
        self.assertEqual(p["crafts"]["sulfuric-acid"], 121)

    def test_full_silo_research_pack_counts(self):
        p = finish_materials(1600, 1000, four_prod3=True)
        expected = {
            "rail": 16020,
            "steel-plate": 18662,
            "concrete": 1000,
            "productivity-module": 534 + 64,
            "electric-engine-unit": 534,
            "flying-robot-frame": 334,
            "battery": 668,
            "accumulator": 0,
            "low-density-structure": 1722,
            "processing-unit": 1688,
            "rocket-fuel": 720,
        }
        self.assertEqual({key: p["targets"][key] for key in expected}, expected)

    def test_minimal_crafts_and_conservation(self):
        for purple, yellow in ((0, 0), (1, 2), (3, 3), (16, 37), (1600, 1000)):
            for silo in (True, False):
                for modules in (True, False):
                    p = finish_materials(
                        purple, yellow, silo_needed=silo, four_prod3=modules
                    )
                    roots = {
                        "production-science-pack": purple,
                        "utility-science-pack": yellow,
                        "rocket-silo": int(silo),
                        "rocket-part": 100,
                        "productivity-module-3": 4 * modules,
                    }
                    for item, need in p["targets"].items():
                        used = sum(row.get(item, 0) for row in p["direct"].values())
                        self.assertEqual(need, roots.get(item, 0) + used, item)
                        if item in p["inputs"]:
                            continue
                        base = _RECIPES[item][0]
                        bonus = 4 if modules and item == "rocket-part" else 0
                        n = p["crafts"][item]
                        self.assertEqual(
                            n * base + n * bonus // 10, need + p["surplus"][item]
                        )
                        self.assertGreaterEqual(p["surplus"][item], 0)
                        if n:
                            self.assertLess(
                                (n - 1) * base + (n - 1) * bonus // 10, need, item
                            )

    def test_invalid_arguments(self):
        for args in ((-1, 0), (0, -1)):
            with self.assertRaises(ValueError):
                finish_materials(*args)
        for args in ((False, 0), (0, 1.0), ("3", 4)):
            with self.assertRaises(TypeError):
                finish_materials(*args)
        for kwargs in ({"four_prod3": "false"}, {"silo_needed": 0}):
            with self.assertRaises(TypeError):
                finish_materials(0, 0, **kwargs)


if __name__ == "__main__":
    unittest.main()
