import unittest
from planforge.validation import validate_plan, calculate_effort

def task(i,h,deps=None):
    return {"id":i,"estimated_hours":h,"depends_on":deps or []}

class ValidationTests(unittest.TestCase):
    def test_valid(self):
        tasks=[task("a",4),task("b",6,["a"])]
        self.assertEqual(calculate_effort(tasks),10)
        self.assertTrue(validate_plan(tasks,10)["valid"])
    def test_over_capacity(self): self.assertFalse(validate_plan([task("a",11)],10)["valid"])
    def test_cycle(self): self.assertIn("Dependency cycle detected",validate_plan([task("a",1,["b"]),task("b",1,["a"])],10)["errors"])
    def test_missing_dependency(self): self.assertFalse(validate_plan([task("a",1,["missing"])],10)["valid"])
    def test_duplicates(self): self.assertFalse(validate_plan([task("a",1),task("a",2)],10)["valid"])
    def test_invalid_hours(self):
        for h in [float("nan"),float("inf"),-1,True,"3"]:
            with self.subTest(h=h): self.assertFalse(validate_plan([task("a",h)],10)["valid"])
    def test_empty(self): self.assertFalse(validate_plan([],10)["valid"])

    def test_fractional_over_capacity(self):
        self.assertFalse(validate_plan([task("a",1.00001)],1)["valid"])
    def test_decimal_boundary(self):
        self.assertTrue(validate_plan([task("a",0.1),task("b",0.2)],0.3)["valid"])
    def test_huge_integer(self):
        self.assertFalse(validate_plan([task("a",10**1000)],1)["valid"])
        self.assertFalse(validate_plan([task("a",1)],10**1000)["valid"])
    def test_total_overflow(self):
        self.assertFalse(validate_plan([task("a",1e308),task("b",1e308)],1e308)["valid"])
