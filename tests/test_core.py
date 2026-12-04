import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from experiments import DIMENSIONS, demos, evaluate, new_experiment, position_counts
from models import estimate_cost, generate, compare, ProviderError
from storage import save, history

class CoreTests(unittest.TestCase):
    def test_position_counts(self):
        records = [{'blind': True, 'preference': choice} for choice in ('A', 'A', 'B', 'Tie', 'Neither', None)]
        records.append({'blind': False, 'preference': 'A'})
        self.assertEqual(position_counts(records), {'A': 2, 'B': 1, 'Tie': 1, 'Neither': 1})
        self.assertEqual(position_counts([]), {'A': 0, 'B': 0, 'Tie': 0, 'Neither': 0})

    @patch('experiments.random.SystemRandom.shuffle')
    def test_blind_order(self, shuffle):
        shuffle.side_effect = lambda answers: answers.reverse()
        answers = [{'model': 'first'}, {'model': 'second'}]
        record = new_experiment('prompt', 'Custom', answers, True, 'live')
        self.assertEqual(record['responses'], answers[::-1])
        scores = {side: {d: None for d in DIMENSIONS} for side in 'AB'}
        rated = evaluate(record, 'A', scores)
        self.assertEqual(rated['responses'][0]['model'], 'second')
        self.assertEqual(answers[0]['model'], 'first')
        shuffle.assert_called_once()
        new_experiment('prompt', 'Custom', answers, False, 'live')
        shuffle.assert_called_once()

    def test_cost(self):
        self.assertAlmostEqual(estimate_cost('openai/gpt-oss-20b', 1000, 2000), .00089)
        self.assertIsNone(estimate_cost('openai/gpt-oss-20b', None, 2000))

    def test_demo_vote_and_storage(self):
        case = demos()[0]
        record = new_experiment(case['prompt'], case['category'], case['responses'], True, 'demo', case['source'])
        self.assertEqual({r['model'] for r in record['responses']}, {'gpt-4', 'claude-v1'})
        self.assertIsNone(record['preference'])
        scores = {s: {d: 3 for d in DIMENSIONS} for s in 'AB'}
        rated = evaluate(record, 'Tie', scores)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'test.sqlite3'
            save(rated, path)
            save(rated, path)
            self.assertEqual(history(path), [rated])
        with self.assertRaises(ValueError):
            evaluate(record, None, scores)

    @patch('models.requests.post')
    def test_groq(self, post):
        post.return_value = Mock(status_code=200, ok=True, is_redirect=False)
        post.return_value.json.return_value = {'choices':[{'message':{'content':'answer'},'finish_reason':'stop'}], 'usage':{'prompt_tokens':10,'completion_tokens':20,'total_tokens':30},'model':'openai/gpt-oss-20b'}
        r = generate('openai/gpt-oss-20b', 'prompt', {'groq':'secret'})
        self.assertEqual(r['total_tokens'], 30)
        self.assertEqual(r['text'], 'answer')
        self.assertNotIn('secret', str(r))

    @patch('models.requests.post')
    def test_gemini(self, post):
        post.return_value = Mock(status_code=200, ok=True, is_redirect=False)
        post.return_value.json.return_value = {'candidates':[{'content':{'parts':[{'text':'hidden', 'thought':True},{'text':'answer'}]},'finishReason':'STOP'}], 'usageMetadata':{'promptTokenCount':10,'candidatesTokenCount':20,'thoughtsTokenCount':15,'totalTokenCount':45}}
        r = generate('gemini-3.5-flash-lite','prompt', {'gemini':'secret'})
        self.assertEqual(r['output_tokens'], 35)
        self.assertEqual(r['text'], 'answer')

    @patch('models.requests.post')
    def test_rate_limit(self, post):
        post.return_value = Mock(status_code=429)
        with self.assertRaisesRegex(ProviderError, 'rate limit'):
            generate('openai/gpt-oss-20b', 'prompt', {'groq':'secret'})
        self.assertEqual(post.call_count, 1)

    def test_missing_key(self):
        results, errors = compare('prompt', ['openai/gpt-oss-20b','gemini-3.5-flash-lite'], {})
        self.assertFalse(results)
        self.assertEqual(len(errors), 2)

if __name__ == '__main__':
    unittest.main()
