# Limites da separação automática de stems

Protocolo e texto de Arthur Moura Barbosa para a pós-graduação lato sensu em Produção Musical da Faculdade Central de Minas.

O corpus controlado é gerado no código. A grade usa o HT Demucs. En Den Dino entra só como trecho de 20 segundos, com stems alinhados. A pasta `audio-autor/` fica de fora do Git.

- [Proposta](docs/proposta.pdf)
- [Artigo](docs/artigo.pdf)
- [Relatório](docs/resultados.pdf)
- Front: https://stems-producao.vercel.app
- Repositório: https://github.com/koletivohub/stems-producao

Para repetir a medida:

```bash
cd experimento
python3.9 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python run_experiment.py
```

`finalize.py` reaproveita os WAVs já exportados e separa apenas En Den Dino.
