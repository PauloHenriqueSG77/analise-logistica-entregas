"""Logística de entregas Olist: lead time, atraso por rota/estado, origem e frete.

Recorte: pedidos entregues com data de entrega e prazo estimado.
Atraso = DATE(entrega) > DATE(prazo) (dia-calendário; prazo é meia-noite).
Rota = UF do vendedor principal (item de maior preço) -> UF do cliente.
"""
import os, pathlib, sqlite3
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = pathlib.Path(os.environ.get("OLIST_DATA", "/tmp/olist"))
MIN_ROTA = 300

def load(data=DATA):
    orders = pd.read_csv(data / "olist_orders_dataset.csv", parse_dates=[
        "order_purchase_timestamp", "order_delivered_carrier_date",
        "order_delivered_customer_date", "order_estimated_delivery_date"])
    customers = pd.read_csv(data / "olist_customers_dataset.csv")
    items = pd.read_csv(data / "olist_order_items_dataset.csv",
                        parse_dates=["shipping_limit_date"])
    sellers = pd.read_csv(data / "olist_sellers_dataset.csv")
    d = orders[orders.order_status == "delivered"].dropna(
        subset=["order_delivered_customer_date", "order_estimated_delivery_date"]).copy()
    agg = items.groupby("order_id").agg(
        itens=("order_item_id", "count"), preco=("price", "sum"),
        frete=("freight_value", "sum"), vendedores=("seller_id", "nunique"),
        limite_despacho=("shipping_limit_date", "max")).reset_index()
    principal = (items.sort_values("price", ascending=False)
                 .drop_duplicates("order_id")[["order_id", "seller_id"]])
    df = (d.merge(customers[["customer_id", "customer_state"]], on="customer_id")
            .merge(agg, on="order_id").merge(principal, on="order_id")
            .merge(sellers[["seller_id", "seller_state"]], on="seller_id"))
    return preparar(df)

def preparar(df):
    df = df.copy()
    dia = lambda s: pd.to_datetime(s).dt.normalize()
    df["lead_dias"] = (df.order_delivered_customer_date
                       - df.order_purchase_timestamp).dt.total_seconds() / 86400
    df["prazo_dias"] = (dia(df.order_estimated_delivery_date)
                        - dia(df.order_purchase_timestamp)).dt.days
    df["atrasado"] = dia(df.order_delivered_customer_date) > dia(df.order_estimated_delivery_date)
    df["dias_atraso"] = (dia(df.order_delivered_customer_date)
                         - dia(df.order_estimated_delivery_date)).dt.days
    df["preparo_dias"] = (df.order_delivered_carrier_date
                          - df.order_purchase_timestamp).dt.total_seconds() / 86400
    df["transito_dias"] = (df.order_delivered_customer_date
                           - df.order_delivered_carrier_date).dt.total_seconds() / 86400
    df["despacho_atrasado"] = (dia(df.order_delivered_carrier_date)
                               > dia(df.limite_despacho))
    df["rota"] = df.seller_state + "→" + df.customer_state
    df["mesma_uf"] = df.seller_state == df.customer_state
    df["frete_pct"] = df.frete / (df.preco + df.frete) * 100
    return df

def resumo(df, coluna, minimo=1):
    g = df.groupby(coluna).agg(
        pedidos=("order_id", "count"), atrasados=("atrasado", "sum"),
        lead_mediano=("lead_dias", "median"),
        lead_p90=("lead_dias", lambda s: s.quantile(0.9)),
        prazo_mediano=("prazo_dias", "median"),
        frete_mediano=("frete", "median")).reset_index()
    g["taxa_atraso_pct"] = g.atrasados / g.pedidos * 100
    return g[g.pedidos >= minimo].sort_values("taxa_atraso_pct", ascending=False)

def conferir_sql(df):
    cols = ["order_id", "customer_state", "seller_state", "rota", "atrasado",
            "lead_dias", "frete"]
    con = sqlite3.connect(":memory:")
    df[cols].assign(atrasado=df.atrasado.astype(int)).to_sql("pedidos", con, index=False)
    sql = (ROOT / "sql/01_logistica.sql").read_text()
    check = pd.read_sql(sql, con)
    assert int(check.pedidos.sum()) == len(df)
    assert int(check.atrasados.sum()) == int(df.atrasado.sum())
    destino = resumo(df, "customer_state")
    merged = check.merge(destino, left_on="estado_destino", right_on="customer_state")
    assert (merged.pedidos_x == merged.pedidos_y).all()
    assert (merged.atrasados_x == merged.atrasados_y).all()
    return check

def grafico(destino, rotas, path):
    top = destino.head(8).iloc[::-1]
    rot = rotas.head(6).iloc[::-1]
    W, H = 980, 560
    def barras(dados, x0, titulo, rotulo):
        out = [f'<text x="{x0}" y="42" fill="#f5f0e8" font-size="19" font-weight="700">{titulo}</text>']
        maxv = dados.taxa_atraso_pct.max()
        for k, (_, r) in enumerate(dados.iterrows()):
            y = 70 + k * 56
            w = 300 * r.taxa_atraso_pct / maxv
            out.append(f'<text x="{x0}" y="{y+16}" fill="#cfc8bd" font-size="14">{rotulo(r)}</text>')
            out.append(f'<rect x="{x0+86}" y="{y}" width="{w:.0f}" height="24" rx="6" fill="#ff7a1a"/>')
            out.append(f'<text x="{x0+94+w:.0f}" y="{y+17}" fill="#f5f0e8" font-size="14" font-weight="700">{r.taxa_atraso_pct:.2f}%</text>')
        return out
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
             '<rect width="100%" height="100%" fill="#171219"/>',
             '<text x="36" y="42" fill="#f5f0e8" font-size="1"></text>']
    parts += barras(top, 36, "Atraso por estado de destino", lambda r: r.customer_state)
    parts += barras(rot, 520, "Rotas com mais atraso (≥300 pedidos)", lambda r: r.rota)
    parts.append('<text x="36" y="535" fill="#8f867c" font-size="13">Olist 2016–2018 · atraso = entrega depois do dia prometido · oguro</text></svg>')
    path.write_text("\n".join(parts))

if __name__ == "__main__":
    df = load()
    conferir_sql(df)
    destino = resumo(df, "customer_state", 300)
    origem = resumo(df, "seller_state", 300)
    rotas = resumo(df, "rota", MIN_ROTA)
    destino.round(2).to_csv(ROOT / "results/atraso_por_estado.csv", index=False)
    origem.round(2).to_csv(ROOT / "results/origem_vendedor.csv", index=False)
    rotas.round(2).to_csv(ROOT / "results/rotas.csv", index=False)
    grafico(destino, rotas, ROOT / "results/logistica.svg")
    valido = df[(df.preparo_dias >= 0) & (df.transito_dias >= 0)]
    print("pedidos", len(df), "atrasados", int(df.atrasado.sum()),
          "taxa", round(df.atrasado.mean() * 100, 2))
    print("lead mediana/p90", round(df.lead_dias.median(), 2),
          round(df.lead_dias.quantile(.9), 2), "prazo mediano", df.prazo_dias.median())
    print("atraso dias mediana/media", df.loc[df.atrasado, "dias_atraso"].median(),
          round(df.loc[df.atrasado, "dias_atraso"].mean(), 2))
    print("preparo/transito mediana valido", round(valido.preparo_dias.median(), 2),
          round(valido.transito_dias.median(), 2), "anomalias etapa", len(df) - len(valido))
    print("transito mediano no prazo/atrasado",
          round(valido[~valido.atrasado].transito_dias.median(), 2),
          round(valido[valido.atrasado].transito_dias.median(), 2))
    print("despacho atrasado %", round(df.despacho_atrasado.mean() * 100, 2),
          "atraso entrega se despacho atrasado/no limite",
          round(df[df.despacho_atrasado].atrasado.mean() * 100, 2),
          round(df[~df.despacho_atrasado].atrasado.mean() * 100, 2))
    print("mesma UF", df.groupby("mesma_uf").agg(
        n=("order_id", "count"), lead=("lead_dias", "median"),
        taxa=("atrasado", lambda s: round(s.mean() * 100, 2)),
        frete=("frete", "median")).round(2).to_string())
    print("frete mediana/media/pct mediano", round(df.frete.median(), 2),
          round(df.frete.mean(), 2), round(df.frete_pct.median(), 2))
    print("multi vendedor", int((df.vendedores > 1).sum()))
    print("\nDESTINO\n", destino.head(8).round(2).to_string(index=False))
    print("\nORIGEM\n", origem.head(6).round(2).to_string(index=False))
    print("\nROTAS\n", rotas.head(8).round(2).to_string(index=False))
    print("\nVOLUME\n", rotas.sort_values("pedidos", ascending=False).head(5).round(2).to_string(index=False))
