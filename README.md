# Logística de entregas — lead time, rotas e frete (Olist) ツ

Projeto de **estudo** em análise de dados (em formação, sem senioridade),
ligado à minha experiência real de almoxarifado e logística: olhar a
entrega como operação, não só como taxa de atraso.

> **Onde a entrega quebra — no preparo do vendedor, no trânsito da
> transportadora ou no prazo prometido? E qual rota atacar primeiro?**

![Atraso por estado de destino e rotas com mais atraso](results/logistica.svg)

## Resultado em uma frase

O prazo prometido já é folgado (mediana de **24 dias** para um lead time
real mediano de **10,22 dias**) e mesmo assim **6,77% atrasam** — e quem
atrasa, atrasa feio: mediana de **7 dias** além do prometido. O gargalo
não é o preparo (mediana de 2,2 dias), é o **trânsito**: nos pedidos
atrasados o trânsito mediano salta de 6,95 para **26,2 dias**. A rota
que mais pede ação pelo volume é **SP→RJ**: 8.155 pedidos e **14,13% de
atraso** — perto no mapa, ruim na operação.

## Números conferidos

Recorte: **96.470 pedidos entregues** com data de entrega e prazo
estimado (base Olist 2016–2018). Os mesmos totais e o atraso por estado
são calculados em **SQL** (`sql/01_logistica.sql`, SQLite) e em
**Pandas** (`src/logistica.py`); o script compara os dois e falha se
divergirem.

| Indicador | Valor |
|---|---:|
| Pedidos entregues analisados | 96.470 |
| Atrasados (entrega depois do dia prometido) | 6.534 (6,77%) |
| Lead time mediano (compra → entrega) | 10,22 dias (p90: 23,10) |
| Prazo prometido mediano | 24 dias |
| Atraso de quem atrasa | mediana 7 dias · média 10,62 |
| Preparo mediano (compra → transportadora) | 2,2 dias |
| Trânsito mediano (transportadora → cliente) | 7,1 dias |
| Trânsito mediano no prazo × atrasado | 6,95 × 26,2 dias |
| Frete mediano por pedido | R$ 17,17 (18,33% do total pago) |

## Atraso por estado de destino (≥ 300 pedidos)

| Destino | Pedidos | Taxa de atraso | Lead mediano | Lead p90 | Frete mediano |
|---|---:|---:|---:|---:|---:|
| AL | 397 | 21,41% | 22,33 d | 39,45 d | R$ 34,15 |
| MA | 717 | 17,43% | 19,19 d | 34,32 d | R$ 35,46 |
| SE | 335 | 15,22% | 18,01 d | 35,46 d | R$ 31,98 |
| PI | 476 | 13,87% | 16,29 d | 30,07 d | R$ 34,30 |
| CE | 1.279 | 13,76% | 18,21 d | 34,72 d | R$ 27,69 |
| BA | 3.256 | 12,16% | 16,91 d | 31,81 d | R$ 22,07 |
| RJ | 12.350 | 12,11% | 12,04 d | 29,09 d | R$ 17,98 |
| PA | 946 | 11,21% | 21,08 d | 39,23 d | R$ 29,00 |

Nordeste/Norte concentram taxa e lead time — esperado pela distância.
O ponto fora da curva é o **RJ**: volume alto (12.350), lead mediano
curto (12,04 dias) e ainda assim 12,11% de atraso. Distância não
explica; operação na rota explica. Tabela completa em
[`results/atraso_por_estado.csv`](results/atraso_por_estado.csv).

## Rotas (UF do vendedor → UF do cliente, ≥ 300 pedidos)

| Rota | Pedidos | Taxa de atraso | Lead mediano | Prazo mediano | Frete mediano |
|---|---:|---:|---:|---:|---:|
| SP→MA | 492 | 18,90% | 19,54 d | 31 d | R$ 35,68 |
| SP→PI | 329 | 16,41% | 16,77 d | 30 d | R$ 34,17 |
| **SP→RJ** | **8.155** | **14,13%** | **12,84 d** | **25 d** | **R$ 17,80** |
| SP→CE | 969 | 13,73% | 18,36 d | 32 d | R$ 27,13 |
| SP→BA | 2.308 | 12,87% | 17,68 d | 30 d | R$ 20,92 |
| SP→ES | 1.459 | 12,34% | 13,60 d | 25 d | R$ 17,92 |
| PR→RJ | 969 | 12,07% | 14,03 d | 29 d | R$ 20,21 |
| SP→SP | 30.723 | 4,65% | 6,55 d | 18 d | R$ 12,60 |

Quase tudo nasce em SP (68.388 pedidos, 70,9% da base): a malha é
centralizada, então qualquer problema de coleta/transbordo em SP vira
problema do país inteiro. Pedido dentro da mesma UF atrasa **4,51%**
(lead mediano 6,54 dias, frete mediano R$ 12,70); fora da UF, **8,05%**
(12,79 dias, R$ 19,04). Tabela completa em
[`results/rotas.csv`](results/rotas.csv) e origem do vendedor em
[`results/origem_vendedor.csv`](results/origem_vendedor.csv).

## O despacho do vendedor importa — mas não é o gargalo

5,77% dos pedidos foram despachados depois do limite de envio do
vendedor (`shipping_limit_date`). Quando isso acontece, a entrega
atrasa em **26,21%** dos casos, contra 5,58% quando o despacho sai no
limite. Ou seja: despacho atrasado quase quintuplica o risco, mas como
só 5,77% despacham tarde, a maior parte dos 6.534 atrasos nasce depois
da coleta — no trânsito (26,2 dias de mediana nos atrasados).

## Recomendação: indicador com dono, por rota

Taxa de atraso geral não tem dono; rota tem. Proposta de painel semanal:

| Indicador | Dono | Meta/ação |
|---|---|---|
| Taxa de atraso SP→RJ e rotas ≥ 300 pedidos | Operações/Logística | Revisar coleta, transbordo e transportadora da rota; atacar causa, não sintoma |
| Lead time p90 por estado de destino | Operações/Logística | p90 mostra a cauda que a mediana esconde (AL: 39,45 d) |
| % despacho após o limite do vendedor | Marketplace/Vendedores | Janela de coleta e checagem pré-expedição; alerta antes do limite vencer |
| Prazo prometido × lead real por rota | Produto/Pricing | Prazo folgado demais esconde problema e piora conversão; apertar onde o p90 permite |
| Frete mediano e % do total por rota | Comercial/Pricing | Frete alto com atraso alto (NE) é o pior dos dois mundos para o cliente |

Primeira ação: **SP→RJ** (maior volume entre as rotas ruins) e
**SP→BA/SP→CE** (volume relevante no Nordeste). Antes de mexer no prazo
prometido, olhar a janela de coleta e o transbordo — prometer mais
prazo só maquia o indicador.

## Método

1. **Recorte**: `order_status = 'delivered'` com data de entrega e prazo
   estimado (96.470 de 96.478 entregues; 8 sem data de entrega fora).
2. **Atraso em dia-calendário**: `DATE(entrega) > DATE(prazo)` — o prazo
   estimado é meia-noite, então comparar timestamp marcaria entrega no
   dia prometido como atraso. Entregou no dia, está no prazo.
3. **Lead time** = compra → entrega; **preparo** = compra →
   transportadora; **trânsito** = transportadora → cliente. Etapas com
   duração negativa (189 pedidos, inconsistência da base) ficam fora das
   medianas de etapa, declaradas aqui.
4. **Rota**: UF do vendedor principal (item de maior preço do pedido) →
   UF do cliente. 1.275 pedidos têm mais de um vendedor; usar o
   principal evita contar o mesmo pedido em várias rotas.
5. **Frete**: soma de `freight_value` dos itens do pedido.
6. **Corte mínimo de 300 pedidos** para estado/rota entrar no ranking —
   taxa com n pequeno é ruído.

## Limites honestos

- Base histórica 2016–2018, anonimizada: não é a operação atual de
  ninguém e não tem transportadora identificada — dá para apontar a
  rota, não a empresa.
- UF é grosseira: SP→RJ mistura capital e interior; cidade/CEP daria a
  rota de verdade.
- Correlação não é causa: despacho atrasado e entrega atrasada andam
  juntos, mas vendedor desorganizado pode ser sintoma de outra coisa.
- Só pedidos entregues entram; cancelados e devolvidos ficam fora, então
  a taxa é sobre quem recebeu, não sobre quem comprou.
- Os CSVs brutos não vão para o repositório; só os resumos agregados.

## Como rodar

Baixe o *Brazilian E-Commerce Public Dataset by Olist* no Kaggle,
extraia os CSVs e aponte a pasta:

```bash
pip install pandas
OLIST_DATA=/caminho/para/csvs python3 src/logistica.py
python3 -m unittest discover -s tests   # 4 testes
```

## Estrutura

```
sql/01_logistica.sql            atraso por estado em SQL (SQLite)
src/logistica.py                preparo, resumos, conferência, gráfico
tests/test_logistica.py         dia-calendário, despacho, rota, frete
results/atraso_por_estado.csv   destino: pedidos, atraso, lead, frete
results/origem_vendedor.csv     origem do vendedor, mesmo desenho
results/rotas.csv               rotas ≥ 300 pedidos
results/logistica.svg           gráfico do README
```

## Parâmetros de segurança e código limpo

Regra permanente dos meus projetos (definida em 30/12/2026): revisar antes
de publicar — nenhum segredo no frontend, entradas validadas, consultas
parametrizadas, saída escapada contra XSS, permissão conferida em acesso
por id (IDOR/BOLA), servidor sem chamar endereço arbitrário (SSRF), senha
só com hash forte e salt, limite contra abuso de requisições, rotas
administrativas sem exposição/enumeração e erro genérico para o usuário.
Código limpo: nomes claros, funções pequenas com uma responsabilidade,
erro explícito, testes das regras e refatoração sem mudar comportamento.
Abaixo, o que se aplica **neste** projeto — sem afirmar proteção que ele
não tem.

- **Aplica:** nenhum segredo nem dado pessoal no repositório (base
  pública anonimizada, só resumos agregados publicados); números
  conferidos em duas ferramentas (SQL × Pandas) com `assert` explícito
  se divergirem; regras de negócio nomeadas e testadas (atraso em
  dia-calendário, despacho após limite, corte mínimo de volume);
  limites e anomalias da base declarados neste README.
- **Não se aplica:** não há servidor, login, senha, formulário, upload,
  pagamento nem rota administrativa — então XSS, CSRF, IDOR/BOLA, SSRF,
  rate limit e hash de senha não têm onde atuar aqui. A consulta SQL é
  fixa, sem entrada de usuário (nada para parametrizar); se um dia ela
  receber filtro externo, entra parametrizada. O SVG é gerado só de
  números e siglas calculados, sem texto vindo de fora.
- **Código limpo:** funções separadas por responsabilidade (carregar,
  preparar, resumir, conferir, graficar), constante de corte nomeada e
  testes das regras centrais.

<sub>oguro</sub>
