"""Auditable bag-of-words Naive Bayes baseline; training uses historical labels only."""
import math
from collections import Counter, defaultdict

from .storage import tokens


class TextBaseline:
    def fit(self, rows):
        self.documents = Counter()
        self.words = defaultdict(Counter)
        self.vocabulary = set()
        for row in rows:
            label = (row['category'], row['subcategory'])
            terms = tokens(row['title'] + ' ' + row['description'])
            self.documents[label] += 1
            self.words[label].update(terms)
            self.vocabulary.update(terms)
        return self

    def predict(self, text):
        ranked = self.predict_scores(text)
        return (ranked[0]['category'], ranked[0]['subcategory']) if ranked else ('unknown', 'unknown')

    def predict_scores(self, text):
        """Normalized model probabilities, NOT calibrated accuracy estimates."""
        terms = tokens(text) & self.vocabulary
        if not self.documents or not terms:
            return []
        total = sum(self.documents.values())
        def score(label):
            counts = self.words[label]
            denominator = sum(counts.values()) + len(self.vocabulary)
            return math.log(self.documents[label] / total) + sum(math.log((counts[word] + 1) / denominator) for word in terms)
        scores = {label: score(label) for label in sorted(self.documents)}
        peak = max(scores.values())
        weights = {label: math.exp(value - peak) for label, value in scores.items()}
        denominator = sum(weights.values())
        return sorted([{'category': label[0], 'subcategory': label[1], 'probability': value / denominator}
                       for label, value in weights.items()], key=lambda row: (-row['probability'], row['category'], row['subcategory']))

    def export(self):
        return {'algorithm':'multinomial-naive-bayes; binary term counts; Laplace smoothing',
                'training_rows':sum(self.documents.values()),'vocabulary':sorted(self.vocabulary),
                'classes':[{'category':label[0],'subcategory':label[1],'documents':count,'words':dict(self.words[label])}
                           for label,count in sorted(self.documents.items())]}
