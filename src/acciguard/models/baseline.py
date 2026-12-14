from sklearn.dummy import DummyClassifier


def make_baseline(random_state: int = 42) -> DummyClassifier:
    """Baseline mayoritario para medir el valor añadido de modelos entrenados."""
    return DummyClassifier(strategy="most_frequent", random_state=random_state)
