from excelrag.features.query.orchestration.diagram import mermaid


def test_diagram_names_every_node_of_both_graphs() -> None:
    text = mermaid()
    for node in ("route", "retrieve", "sql", "assemble", "gate", "generate", "verify", "retry"):
        assert node in text
