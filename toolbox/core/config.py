import json
import os
import shutil
from dataclasses import asdict, dataclass, fields
from pathlib import Path


@dataclass
class Config:
    raiz_clientes: str = ""
    central_arquivos: str = ""


def pasta_dados() -> Path:
    env = os.environ.get("TOOLBOX_DADOS")
    pasta = Path(env) if env else Path(os.environ["LOCALAPPDATA"]) / "ToolboxFiscal"
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta


def pasta_temp() -> Path:
    pasta = pasta_dados() / "temp"
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta


def limpar_temp() -> None:
    shutil.rmtree(pasta_dados() / "temp", ignore_errors=True)
    pasta_temp()


def carregar() -> Config:
    try:
        dados = json.loads((pasta_dados() / "config.json").read_text(encoding="utf-8"))
        nomes = {f.name for f in fields(Config)}
        return Config(**{k: v for k, v in dados.items() if k in nomes})
    except (OSError, ValueError, AttributeError, TypeError):
        return Config()


def salvar(cfg: Config) -> None:
    destino = pasta_dados() / "config.json"
    tmp = destino.with_suffix(".tmp")
    tmp.write_text(json.dumps(asdict(cfg), ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, destino)
