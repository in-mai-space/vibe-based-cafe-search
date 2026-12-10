import pandas as pd

from cafe import extractor_v2


class FakeModel:
    TERMS = {
        "The couches by the fireplace are lovely.": {"comfort": "cozy"},
        "Loud music and bright windows.": {"noise_energy": "loud", "light": "windows"},
    }

    def vibe_terms(self, sentences):
        return [self.TERMS.get(s, {}) for s in sentences]


SENTENCES = pd.DataFrame(
    {
        "business_id": ["a", "a", "b", "c"],
        "sentence": [
            "The couches by the fireplace are lovely.",
            "Great bagels.",
            "Loud music and bright windows.",
            "Fair prices.",
        ],
    }
)


def test_expand_adds_each_vibe_term():
    assert extractor_v2.expand("Sofa time.", {"comfort": "cozy"}) == "Sofa time. cozy"
    assert extractor_v2.expand("Hi.", {"light": "sunny", "comfort": "cozy"}) == "Hi. cozy sunny"


def test_tag_keeps_only_atmosphere_sentences_with_expansion():
    tagged = extractor_v2.tag(FakeModel(), SENTENCES, batch_size=2)
    assert tagged.to_dict("records") == [
        {"business_id": "a", "text": "The couches by the fireplace are lovely. cozy"},
        {"business_id": "b", "text": "Loud music and bright windows. windows loud"},
    ]


def test_build_docs_joins_sentences_per_cafe():
    tagged = pd.DataFrame({"business_id": ["a", "b", "a"], "text": ["one", "two", "three"]})
    docs = extractor_v2.build_docs(tagged)
    assert list(docs.columns) == ["business_id", "text"]
    assert docs.to_dict("records") == [
        {"business_id": "a", "text": "one three"},
        {"business_id": "b", "text": "two"},
    ]
