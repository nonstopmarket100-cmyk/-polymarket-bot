import streamlit as st
import pandas as pd
import numpy as np

st.set_page_config(page_title="Polymarket Bot & Analyzer", layout="wide")
st.title("📊 Polymarket: Анализатор логов и Симулятор стратегии")

tab1, tab2 = st.tabs(["🤖 Симулятор бота (Paper Trading)", "🔍 Реверс-инжиниринг (USDC + NFT)"])

# --- ВКЛАДКА 1: СИМУЛЯТОР ---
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

# --- ВКЛАДКА 2: АНАЛИЗАТОР ЛОГОВ (USDC + NFT) ---
with tab2:
    st.subheader("Автоматический поиск логики бота по двум файлам Polygonscan")
    st.write("Загрузите два CSV-файла по кошельку бота за один период:")
    
    c1, c2 = st.columns(2)
    usdc_file = c1.file_uploader("1️⃣ Файл USDC (ERC-20 Token Transfers)", type=["csv"], key="usdc")
    nft_file = c2.file_uploader("2️⃣ Файл долей Yes/No (ERC-1155 / NFT Transfers)", type=["csv"], key="nft")
    
    if usdc_file is not None and nft_file is not None:
        try:
            df_usdc = pd.read_csv(usdc_file)
            df_nft = pd.read_csv(nft_file)
            
            df_usdc.columns = [c.strip() for c in df_usdc.columns]
            df_nft.columns = [c.strip() for c in df_nft.columns]
            
            hash_col_u = next((c for c in df_usdc.columns if 'hash' in c.lower()), None)
            hash_col_n = next((c for c in df_nft.columns if 'hash' in c.lower()), None)
            
            val_col_u = next((c for c in df_usdc.columns if 'value' in c.lower() or 'amount' in c.lower() or 'quantity' in c.lower()), None)
            val_col_n = next((c for c in df_nft.columns if 'value' in c.lower() or 'amount' in c.lower() or 'quantity' in c.lower()), None)
            
            time_col = next((c for c in df_nft.columns if 'time' in c.lower() or 'date' in c.lower()), None)
            token_col = next((c for c in df_nft.columns if 'tokenid' in c.lower() or 'token id' in c.lower()), None)

            if not (hash_col_u and hash_col_n and val_col_u and val_col_n):
                st.error("Не удалось автоматически определить столбцы Hash или Value. Проверьте структуру файлов.")
                st.write("Столбцы USDC:", list(df_usdc.columns))
                st.write("Столбцы NFT:", list(df_nft.columns))
            else:
                def clean_num(series):
                    return pd.to_numeric(series.astype(str).str.replace(',', '').str.replace('$', '').str.strip(), errors='coerce')

                df_usdc['usdc_clean'] = clean_num(df_usdc[val_col_u])
                df_nft['shares_clean'] = clean_num(df_nft[val_col_n])
                
                u_grouped = df_usdc.groupby(hash_col_u)['usdc_clean'].sum().reset_index()
                merged = pd.merge(df_nft, u_grouped, left_on=hash_col_n, right_on=hash_col_u, how='inner')
                
                merged = merged[(merged['shares_clean'] > 0) & (merged['usdc_clean'] > 0)].copy()
                merged['calc_price'] = (merged['usdc_clean'] / merged['shares_clean']).round(4)
                merged = merged[(merged['calc_price'] >= 0.01) & (merged['calc_price'] <= 0.99)]

                if time_col:
                    merged['dt'] = pd.to_datetime(merged[time_col], errors='coerce')
                    merged = merged.sort_values('dt')
                    merged['sec_diff'] = merged['dt'].diff().dt.total_seconds()

                st.success(f"Успешно объединено сделок: {len(merged)}")

                m_a, m_b, m_c, m_d = st.columns(4)
                m_a.metric("Средняя цена входа", f"${merged['calc_price'].mean():.3f}")
                m_b.metric("Медианный ордер ($)", f"${merged['usdc_clean'].median():.2f}")
                m_c.metric("Мин / Макс цена", f"{merged['calc_price'].min():.2f} / {merged['calc_price'].max():.2f}")
                if time_col and merged['sec_diff'].notna().any():
                    valid_diffs = merged['sec_diff'][merged['sec_diff'] > 0]
                    med_sec = valid_diffs.median() if len(valid_diffs) > 0 else 0
                    m_d.metric("Медианный интервал", f"{med_sec:.1f} сек")

                st.markdown("### 📐 Найденные закономерности алгоритма:")
                
                col_res1, col_res2 = st.columns(2)
                with col_res1:
                    st.write("**1. Распределение цен входа (Триггер цены):**")
                    bins = [0, 0.2, 0.4, 0.5, 0.6, 0.8, 1.0]
                    price_dist = pd.cut(merged['calc_price'], bins=bins).value_counts().sort_index()
                    st.dataframe(price_dist.rename("Кол-во сделок"))

                with col_res2:
                    st.write("**2. Сетка размеров ордеров в USDC (Логика объема):**")
                    top_sizes = merged['usdc_clean'].round(0).value_counts().head(8)
                    st.dataframe(top_sizes.rename("Частота использования"))

                if token_col:
                    st.write("**3. Анализ парных рынков (Хеджирование внутри одного TokenID / раунда):**")
                    token_stats = merged.groupby(token_col).agg(
                        trades=('calc_price', 'count'),
                        avg_price=('calc_price', 'mean'),
                        total_usdc=('usdc_clean', 'sum'),
                        total_shares=('shares_clean', 'sum')
                    ).sort_values('trades', ascending=False).head(15)
                    st.dataframe(token_stats)

                st.write("**Детальная таблица склеенных сделок:**")
                cols_to_show = [c for c in [time_col, token_col, 'usdc_clean', 'shares_clean', 'calc_price', 'sec_diff'] if c and c in merged.columns]
                st.dataframe(merged[cols_to_show].head(50), use_container_width=True)

        except Exception as e:
            st.error(f"Ошибка при обработке файлов: {e}")
