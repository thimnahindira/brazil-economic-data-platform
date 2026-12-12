# Eficiência: o que cada escolha economiza

Medido com `python benchmarks/benchmark.py --source sample` em Linux / Python 3.12.3, 2026-12-12. **Dados sintéticos.**

| Medida | Completo | Incremental / otimizado | Ganho |
|---|---|---|---|
| Linhas buscadas na ingestão | 9,639 | 106 | 91x menos |
| Tempo de ingestão (s) | 0.12 | 0.05 | 2.6x |
| dbt `int_observacoes` (s) | 3.77 (full refresh) | 3.65 | 1.0x |
| Raw em disco (KB) | 513 (CSV) | 23 (Parquet zstd) | 22.4x menor |

Como ler: a ingestão incremental busca só a janela de revisão, então o ganho cresce
com o histórico. No dbt, com este volume pequeno, o tempo é quase todo inicialização
da ferramenta (~3 s) e incremental e full refresh empatam; a diferença aparece quando
a tabela tem milhões de linhas. Parquet com compressão reduz armazenamento e leitura.
