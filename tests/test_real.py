import ast
import json
import unittest
from pathlib import Path
from boundaryforge import itergrammar as g
from boundaryforge.iterprobe import freeze, materialize_args
from boundaryforge.real import choose, uniq

ROOT=Path(__file__).resolve().parents[1]

class IteratorGrammarTests(unittest.TestCase):
    def test_toolz_discovery(self):
        cfg=json.loads((ROOT/'adapters/toolz.json').read_text())
        src=(ROOT/'real_sources/toolz_snapshot'/cfg['file']).read_text()
        candidates=g.discover(src,cfg['capabilities'])
        self.assertEqual(len(candidates),5)
        self.assertEqual({c['rule'] for c in candidates},set(g.RULES))
        for candidate in candidates:
            changed=g.compile_patch(src,candidate)
            ast.parse(changed)
            self.assertNotEqual(changed,src)

    def test_no_existing_feature(self):
        cfg=json.loads((ROOT/'adapters/toolz.json').read_text())
        src=(ROOT/'real_sources/toolz_snapshot'/cfg['file']).read_text()
        candidate=g.discover(src,cfg['capabilities'])[0]
        changed=g.compile_patch(src,candidate)
        self.assertNotIn(candidate['id'],[c['id'] for c in g.discover(changed,cfg['capabilities'])])

    def test_same_rule_across_repositories(self):
        cfg=json.loads((ROOT/'adapters/networkx.json').read_text())
        src=(ROOT/'real_sources/networkx_snapshot'/cfg['file']).read_text()
        candidates=g.discover(src,cfg['capabilities'])
        self.assertEqual(len(candidates),1)
        self.assertEqual(candidates[0]['rule'],'stride')
        self.assertIn('pairwise(iterable, cyclic, step=1)',g.compile_patch(src,candidates[0]))

    def test_preserve_first_priority(self):
        a={'args':[1],'kwargs':{},'kind':'change','expected':{'value':[1]}}
        b={'args':[2],'kwargs':{},'kind':'preservation','expected':{'value':[2]}}
        self.assertEqual(uniq([a,b,a]),[a,b])

    def test_mandatory_guards_not_displaced(self):
        cases=g.cases_for('complete',7)
        cases=[{**c,'expected':{'value':[],'iterator':True}} for c in cases]
        plan=choose(cases,96,7)
        self.assertTrue(any('consume' in c for c in plan['witness']))
        self.assertEqual(len(plan['witness']),len(plan['mixed']))
        self.assertEqual(len(plan['witness']),len(plan['feature_only']))
        self.assertEqual(set(c['kind'] for c in plan['witness']),{'change','preservation','interaction'})

    def test_tuple_shape_not_flattened(self):
        self.assertNotEqual(freeze([(1,2)]),freeze([[1,2]]))

    def test_integer_option_not_bool(self):
        c={'args':[2,[1,2]],'kwargs':{'step':True}}
        self.assertEqual(g.oracle('unused','unused','stride',c),{'error':'ValueError'})

    def test_guarded_input_bounded(self):
        args,_=materialize_args({'args':[[1,2]],'kwargs':{},'iterators':{'0':'count'}})
        self.assertEqual([next(args[0]) for _ in range(3)],[1,3,5])
        with self.assertRaises(RuntimeError):list(args[0])

    def test_holdout_seed_changes_cases(self):
        self.assertNotEqual(g.cases_for('shortest',7),g.cases_for('shortest',100010))
        self.assertEqual(g.cases_for('shortest',7),g.cases_for('shortest',7))

    def test_guarded_count_dicts_bounded(self):
        args,_=materialize_args({'args':['a',[0,1]],'kwargs':{'skip_missing':True},'iterators':{'1':'count_dicts'}})
        items=[next(args[1]) for _ in range(4)]
        self.assertEqual(items,[{'a':0},{'b':1},{'a':2},{'b':3}])
        with self.assertRaises(RuntimeError):list(args[1])

    def test_laziness_oracles_for_all_rules(self):
        import sys
        sys.path.insert(0,str(ROOT/'real_sources/toolz_snapshot'))
        try:
            c_short={'args':[[['__count__',0,1],[10,20]]],'kwargs':{'stop_at_shortest':True},'iterators':{'0':'mixed_count'}}
            self.assertEqual(g.oracle('toolz.itertoolz','interleave','shortest',c_short),{'value':[0,10,1,20],'iterator':True})
            c_skip={'args':['a',[0,1]],'kwargs':{'skip_missing':True},'iterators':{'1':'count_dicts'},'consume':4}
            self.assertEqual(g.oracle('toolz.itertoolz','pluck','skip_missing',c_skip),{'value':[0,2,4,6],'iterator':True})
            c_occ={'args':[[-3,1]],'kwargs':{'key':'abs','max_occurrences':2},'iterators':{'0':'count'},'consume':6}
            self.assertEqual(g.oracle('toolz.itertoolz','unique','occurrences',c_occ),{'value':[-3,-2,-1,0,1,2],'iterator':True})
        finally:
            sys.path.pop(0)

    def test_requirements_target_module_and_eager_all_rules(self):
        cfg=json.loads((ROOT/'adapters/toolz.json').read_text())
        src=(ROOT/'real_sources/toolz_snapshot'/cfg['file']).read_text()
        for candidate in g.discover(src,cfg['capabilities']):
            eager=g.compile_patch(src,candidate,'eager')
            ast.parse(eager)
            self.assertNotEqual(eager,src)
        req=g.requirements({'function':'pairwise','rule':'stride','evidence':'test','profile':'pairwise'},'networkx.utils.misc')
        self.assertTrue(req.startswith('# Extend networkx.utils.misc.pairwise: step'))

    def test_unstructured_ablation_matched_budget(self):
        cases=g.cases_for('shortest',7)
        cases=[{**c,'expected':{'value':[],'iterator':True}} for c in cases]
        plan=choose(cases,96,7)
        self.assertIn('unstructured',plan)
        self.assertEqual(len(plan['witness']),len(plan['unstructured']))
        self.assertTrue(any('count' in str(c.get('iterators',{})) for c in plan['witness']))

if __name__=='__main__':unittest.main()
