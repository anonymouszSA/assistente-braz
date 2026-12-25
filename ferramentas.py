"""As ferramentas da IA sem carregar as bibliotecas antes da hora.

A biblioteca do Claude tem mais de dois mil arquivos e a da OpenAI, setecentos: abrir as duas era quase toda a demora
para o Kon aparecer. Aqui cada uma só entra na memória quando alguém a usa.
"""
import importlib
from functools import cached_property


class Depois:
    """Uma biblioteca que só é carregada no primeiro uso."""

    def __init__(self, nome):
        self._nome = nome

    def __getattr__(self, atributo):
        return getattr(importlib.import_module(self._nome), atributo)


class Ferramenta:
    """Uma função que a IA pode chamar. O nome, a explicação e os argumentos saem da própria função."""

    def __init__(self, func):
        self.func, self.name = func, func.__name__

    @property
    def __call__(self):
        return self.func

    @cached_property
    def _texto(self):
        import docstring_parser

        return docstring_parser.parse(self.func.__doc__ or "")

    @cached_property
    def description(self):
        return "\n\n".join(p for p in (self._texto.short_description, self._texto.long_description) if p)

    @cached_property
    def _conferida(self):
        import pydantic

        return pydantic.validate_call(self.func)

    @cached_property
    def input_schema(self):
        import pydantic

        esquema = pydantic.TypeAdapter(self._conferida).json_schema()
        for p in self._texto.params:
            campo = esquema.get("properties", {}).get(p.arg_name)
            if campo is not None and p.description:
                esquema["properties"][p.arg_name] = dict(sorted({"description": p.description, **campo}.items()))  # na ordem do pydantic
        return esquema

    @cached_property
    def do_claude(self):
        from anthropic import beta_tool

        return beta_tool(self.func)

    def call(self, argumentos):
        import pydantic

        if not isinstance(argumentos, dict):
            raise TypeError(f"Input must be a dictionary, got {type(argumentos).__name__}")
        try:
            return self._conferida(**argumentos)
        except pydantic.ValidationError as e:
            raise ValueError(f"Invalid arguments for function {self.name}") from e


beta_tool = Ferramenta  # mesmo nome e mesmo resultado do decorador da biblioteca do Claude


def para_claude(ferramentas):
    """O formato que a biblioteca do Claude espera; o que já está pronto passa direto."""
    return [f.do_claude if isinstance(f, Ferramenta) else f for f in ferramentas]
