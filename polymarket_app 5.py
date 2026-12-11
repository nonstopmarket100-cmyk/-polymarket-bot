import streamlit as st
import pandas as pd
import numpy as np

st.set_page_config(page_title="Polymarket Bot & Analyzer", layout="wide")
st.title("📊 Polymarket: Анализатор логов и Симулятор стратегии")

tab1, tab2 = st.tabs(["🤖 Симулятор бота (Paper Trading)", "🔍 Реверс-инжиниринг логов (CSV)"])

with tab1:
    st.subheader("Симуляция маркет-мейкинга и хеджирования пары (Yes + No)")
    
    col1, col2, col3 = st.columns(3)
    start_balance = col1.number_input("Стартовый баланс ($)", value=2000.0, step=100.0)
    target_pair_cost = col2.slider("Макс. стоимость пары Yes + No ($)", 0.90, 0.99, 0.97, 0.01)
    order_size = col3.number_input("Размер одного ордера ($)", value=50.0, step=10.0)

    if "balance" not in st.session_state:
        st.session_state.balance = start_balance
        st.session_state.yes_shares = 0.0
        st.session_state.no_shares = 0.0
        st.session_state.yes_cost = 0.0
        st.session_state.no_cost = 0.0
        st.session_state.history = []

    if st.button("Сбросить симуляцию"):
        st.session_state.balance = start_balance
        st.session_state.yes_shares = 0.0
        st.session_state.no_shares = 0.0
        st.session_state.yes_cost = 0.0
        st.session_state.no_cost = 0.0
        st.session_state.history = []

    if st.button("▶️ Запустить 10 тиков рынка"):
        for _ in range(10):
            yes_price = round(np.random.uniform(0.35, 0.65), 3)
            no_price = round(1.0 - yes_price + np.random.uniform(-0.03, 0.01), 3)
            
            avg_yes = (st.session_state.yes_cost / st.session_state.yes_shares) if st.session_state.yes_shares > 0 else yes_price
            avg_no = (st.session_state.no_cost / st.session_state.no_shares) if st.session_state.no_shares > 0 else no_price

            action = "Ожидание"
            if st.session_state.balance >= order_size:
                if st.session_state.yes_shares <= st.session_state.no_shares and (yes_price + avg_no) <= target_pair_cost:
                    shares = order_size / yes_price
                    st.session_state.yes_shares += shares
                    st.session_state.yes_cost += order_size
                    st.session_state.balance -= order_size
                    action = f"Куплено YES по {yes_price}"
                elif st.session_state.no_shares < st.session_state.yes_shares and (avg_yes + no_price) <= target_pair_cost:
                    shares = order_size / no_price
                    st.session_state.no_shares += shares
                    st.session_state.no_cost += order_size
                    st.session_state.balance -= order_size
                    action = f"Куплено NO по {no_price}"

            st.session_state.history.append({
                "YES цена": yes_price,
                "NO цена": no_price,
                "Действие": action,
                "Баланс ($)": round(st.session_state.balance, 2),
                "Доли YES": round(st.session_state.yes_shares, 2),
                "Доли NO": round(st.session_state.no_shares, 2)
            })

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Свободный баланс", f"${st.session_state.balance:.2f}")
    m2.metric("Накоплено YES", f"{st.session_state.yes_shares:.2f}")
    m3.metric("Накоплено NO", f"{st.session_state.no_shares:.2f}")
    
    guaranteed_payout = min(st.session_state.yes_shares, st.session_state.no_shares)
    total_spent = st.session_state.yes_cost + st.session_state.no_cost
    m4.metric("Гарант. выплата / Вложено", f"${guaranteed_payout:.2f} / ${total_spent:.2f}")

    if st.session_state.history:
        st.dataframe(pd.DataFrame(st.session_state.history).iloc[::-1], use_container_width=True)

with tab2:
    st.subheader("Загрузите CSV с транзакциями бота для поиска логики")
    uploaded_file = st.file_uploader("Выберите CSV-файл", type=["csv"])
    
    if uploaded_file is not None:
        df = pd.read_csv(uploaded_file)
        st.write("Первые 10 строк файла:")
        st.dataframe(df.head(10))
        st.write("Статистика по числовым столбцам:")
        st.dataframe(df.describe())
