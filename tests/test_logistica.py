import pathlib, sys, unittest
import pandas as pd
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from logistica import preparar, resumo

def base():
    return pd.DataFrame({
        "order_id": ["a", "b", "c"],
        "order_purchase_timestamp": pd.to_datetime(["2018-01-01 10:00"] * 3),
        "order_delivered_carrier_date": pd.to_datetime(
            ["2018-01-03 10:00", "2018-01-06 10:00", "2018-01-02 10:00"]),
        "order_delivered_customer_date": pd.to_datetime(
            ["2018-01-10 23:00", "2018-01-12 01:00", "2018-01-05 09:00"]),
        "order_estimated_delivery_date": pd.to_datetime(
            ["2018-01-10 00:00", "2018-01-10 00:00", "2018-01-10 00:00"]),
        "limite_despacho": pd.to_datetime(
            ["2018-01-04 00:00", "2018-01-04 00:00", "2018-01-04 00:00"]),
        "customer_state": ["BA", "BA", "SP"], "seller_state": ["SP", "SP", "SP"],
        "preco": [100.0, 100.0, 50.0], "frete": [20.0, 30.0, 10.0]})

class TestLogistica(unittest.TestCase):
    def test_entrega_no_dia_prometido_nao_e_atraso(self):
        df = preparar(base())
        self.assertEqual(df.atrasado.tolist(), [False, True, False])
        self.assertEqual(df.dias_atraso.tolist(), [0, 2, -5])
    def test_despacho_apos_limite(self):
        df = preparar(base())
        self.assertEqual(df.despacho_atrasado.tolist(), [False, True, False])
    def test_rota_e_taxa(self):
        df = preparar(base())
        rotas = resumo(df, "rota")
        ba = rotas[rotas.rota == "SP→BA"].iloc[0]
        self.assertEqual(ba.pedidos, 2)
        self.assertEqual(ba.taxa_atraso_pct, 50.0)
        self.assertTrue(df[df.customer_state == "SP"].mesma_uf.iloc[0])
    def test_frete_pct(self):
        df = preparar(base())
        self.assertAlmostEqual(df.frete_pct.iloc[0], 20 / 120 * 100)

if __name__ == "__main__":
    unittest.main()
