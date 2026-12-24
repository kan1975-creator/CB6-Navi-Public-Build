import unittest

def classify(expected, removed, before, after, superseded=False):
    expected, removed, before, after = map(set,(expected,removed,before,after))
    if superseded:
        return {"superseded": sorted(expected | removed)}
    return {"newly_visible": sorted((expected & after)-before),
            "already_visible": sorted(expected & after & before),
            "not_visible": sorted(expected-after),
            "removed_not_visible": sorted(removed-after),
            "removed_still_visible": sorted(removed & after)}

def observe(request, frame, next_request=None):
    # Only a complete, causally tagged CPU observation is eligible.
    if next_request is not None and next_request["ns"] <= frame["ns"]:
        return classify(request["expected"],request["removed"],[],[],True)
    if not frame["complete"] or frame["generation"] != request["generation"] or frame["ns"] < request["ns"]:
        return {"pending": True}
    result=classify(request["expected"],request["removed"],request["before"],frame["visible"])
    result["cpu_observation_ns"]=frame["ns"]-request["ns"]
    return result

class Tests(unittest.TestCase):
    def test_states(self):
        self.assertEqual(classify([1,2,3],[4,5],[1,4],[1,2,5]),{"newly_visible":[2],"already_visible":[1],"not_visible":[3],"removed_not_visible":[4],"removed_still_visible":[5]})
    def test_generation(self):
        r=dict(ns=10,generation=2,expected=[1],removed=[],before=[1])
        f=dict(ns=20,generation=1,complete=True,visible=[1])
        self.assertEqual(observe(r,f),{"pending":True})
        f["generation"]=2
        self.assertEqual(observe(r,f)["cpu_observation_ns"],10)
        self.assertEqual(observe(r,f,dict(ns=15)),{"superseded":[1]})
        f["complete"]=False
        self.assertEqual(observe(r,f),{"pending":True})
    def test_clear(self):
        self.assertEqual(classify([], [1], [1], [])["removed_not_visible"],[1])

if __name__=="__main__":
    unittest.main()
