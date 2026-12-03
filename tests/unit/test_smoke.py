from pathlib import Path


def test_terraform_stacks_exist():
    root = Path(__file__).resolve().parents[2]
    assert (root / "infra" / "envs" / "dev" / "main.tf").exists()
