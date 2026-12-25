"""Offline MiniLM semantic search. Cache model and examples, never a visitor's questions."""

from pathlib import Path
import numpy as np

# Real phrasings let people ask about the concept even without knowing its name.
EXAMPLES = {
    "start": [
        "How do I get started without records?",
        "How do I use the dashboard?",
        "What should I put in each field?",
        "I've never tracked anything, where do I begin?",
    ],
    "overview": [
        "Can you explain my results?",
        "Should I buy now or wait?",
        "Is this purchase too risky?",
        "Which option looks better?",
    ],
    "bars": [
        "What do those lines show?",
        "What is the orange mark on the graph?",
        "Can you explain the bars?",
    ],
    "fixed": [
        "What are fixed expenses?",
        "Where should I include rent and insurance?",
        "What bills do I owe if nobody shows up?",
        "Do I include subscriptions?",
    ],
    "variable": [
        "Where do I enter fuel and supplies?",
        "Do I count soap and gas?",
        "What is a variable cost?",
        "Where do my cleaning products go?",
        "How do I calculate direct costs per customer?",
        "Where does the cost of materials go?",
    ],
    "jobs": [
        "What counts as one job?",
        "How do I estimate quiet and busy months?",
        "What if I run a salon instead of a detailing shop?",
        "Do appointments and orders count?",
        "Can this simulator work for my lawn care business or cleaning company?",
        "Could I use this for my own business?",
    ],
    "cash": [
        "How much is left right after buying?",
        "What is starting cash?",
        "Do unpaid invoices count toward my bank balance?",
        "Do I subtract the purchase before entering my balance?",
    ],
    "price": [
        "How much revenue comes from each booking?",
        "How do I calculate my average ticket?",
        "What do I charge per customer?",
    ],
    "saving": [
        "How do I estimate savings from new equipment?",
        "Does saving labor time count?",
        "Where should I put machine maintenance and upkeep?",
    ],
    "break": [
        "How many jobs do I need to break even?",
        "How many haircuts pay my overhead?",
        "How much work will pay my monthly bills?",
        "How many customers to stay afloat?",
        "How many appointments do I need each month to avoid losing money?",
    ],
    "shortfall": [
        "What does running out of money mean?",
        "How often will I be unable to pay my bills?",
        "Does going into the red mean bankruptcy?",
        "What are the odds my account goes negative?",
    ],
    "median": [
        "How much cash is left after a year?",
        "What does median mean?",
        "Is ending cash my profit?",
    ],
    "paradox": [
        "Why can I end positive and still run short?",
        "How could I make more money but be worse off?",
        "Why is buying riskier even with higher ending cash?",
        "Can the business recover from a negative balance?",
    ],
    "range": ["What is P10 or P90?", "What does the shaded band represent?", "What are percentiles?"],
    "limit": [
        "What does a 5 percent risk limit mean?",
        "Why didn't my risk change when I adjusted the tolerance?",
        "What is the acceptable risk threshold?",
    ],
    "reserve": [
        "How much more cash do I need?",
        "What buffer should I keep in the bank?",
        "How much would I need to set aside before buying?",
        "How is the minimum starting balance calculated?",
    ],
    "ceiling": [
        "What is the most I can afford to spend?",
        "How expensive a machine can I buy?",
        "What is my equipment budget?",
        "What is the price ceiling?",
    ],
    "timing": [
        "When am I most likely to go negative?",
        "How early will the account first run dry?",
        "When do shortfalls happen?",
    ],
    "depth": [
        "How big is the worst gap?",
        "How many months am I in the red?",
        "How long might I be below zero?",
    ],
    "shock": [
        "What if business slows down?",
        "What happens if nobody books?",
        "How do I change the timing of a drop in demand?",
        "What if fewer clients book appointments?",
        "Can I test a recession?",
    ],
    "fred": [
        "What is FRED?",
        "Where did the historical figures come from?",
        "How is the pandemic related to my business?",
    ],
    "sensitivity": [
        "What matters most?",
        "How do I read the sensitivity chart?",
        "What are percentage points?",
        "Which input has the biggest impact?",
    ],
    "paths": [
        "How does Monte Carlo work?",
        "What are the ten thousand simulations?",
        "How are customer numbers generated?",
        "Why are the results repeatable?",
    ],
    "download": ["How do I save the results?", "Can I export to a spreadsheet?"],
    "privacy": [
        "Who sees my data?",
        "Is my information private?",
        "Is this chat sent to another company?",
    ],
    "terms": [
        "Does waiting mean buying later?",
        "Can I finance it with a loan?",
        "What is the difference between buying and waiting?",
    ],
    "limits": [
        "What are the limitations of the simulator?",
        "How reliable is the forecast?",
        "Does this include tax or seasonality?",
        "What if clients pay invoices late?",
    ],
    "payback": [
        "How long to recoup the price of the machine?",
        "How long until this pays for itself?",
        "When will I make back the cost of the equipment?",
    ],
}


class Matcher:
    def __init__(self):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        root = Path(__file__).resolve().parent
        self.tokenizer = Tokenizer.from_file(str(root / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=128)
        self.tokenizer.enable_padding(length=None)
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        options.add_session_config_entry("session.intra_op.allow_spinning", "0")
        self.model = ort.InferenceSession(
            str(root / "model_quantized.onnx"),
            sess_options=options,
            providers=["CPUExecutionProvider"],
        )
        labels, texts = zip(*[(k, q) for k, questions in EXAMPLES.items() for q in questions])
        self.labels = labels
        self.examples = np.vstack([self.encode(texts[i : i + 12]) for i in range(0, len(texts), 12)])

    def encode(self, texts):
        batch = self.tokenizer.encode_batch(list(texts))
        data = {
            name: np.array([getattr(item, field) for item in batch], dtype=np.int64)
            for name, field in [
                ("input_ids", "ids"),
                ("attention_mask", "attention_mask"),
                ("token_type_ids", "type_ids"),
            ]
        }
        states = self.model.run(["last_hidden_state"], data)[0]
        mask = data["attention_mask"][:, :, None].astype(np.float32)
        pooled = (states * mask).sum(axis=1) / mask.sum(axis=1).clip(min=1)
        return pooled / np.maximum(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-9)

    def match(self, question):
        similarities = self.examples @ self.encode([question[:500]])[0]
        index = int(np.argmax(similarities))
        return self.labels[index], float(similarities[index])
