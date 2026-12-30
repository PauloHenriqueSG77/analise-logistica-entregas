-- Atraso por estado de destino (conferência dos totais do Pandas).
-- atrasado já vem como 0/1 pela regra dia-calendário:
-- DATE(entrega) > DATE(prazo prometido).
SELECT
    customer_state AS estado_destino,
    COUNT(*) AS pedidos,
    SUM(atrasado) AS atrasados,
    ROUND(100.0 * SUM(atrasado) / COUNT(*), 2) AS taxa_atraso_pct,
    ROUND(AVG(lead_dias), 2) AS lead_medio_dias,
    ROUND(AVG(frete), 2) AS frete_medio
FROM pedidos
GROUP BY customer_state
ORDER BY taxa_atraso_pct DESC;
