import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import yfinance as yf
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

# НАСТРОЙКА СТРАНИЦЫ
st.set_page_config(
    page_title="CryptoView Live - AI Pattern Finder",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# CSS ДЛЯ ЧЕРНО-ЗЕЛЕНОЙ ТЕМЫ
st.markdown("""
<style>
    :root {
        --bg-primary: #0a0a0a;
        --bg-secondary: #111111;
        --bg-card: #1a1a1a;
        --accent-green: #00ff88;
        --accent-green-dark: #00cc66;
        --text-primary: #ffffff;
        --text-secondary: #cccccc;
        --positive: #00ff88;
        --negative: #ff4444;
        --border: #333333;
    }

    .stApp {
        background-color: var(--bg-primary);
        color: var(--text-primary);
    }

    h1, h2, h3, h4, h5, h6 {
        color: var(--text-primary) !important;
    }

    .stButton button {
        background: linear-gradient(45deg, var(--accent-green), var(--accent-green-dark)) !important;
        color: var(--bg-primary) !important;
        border: none !important;
        border-radius: 12px !important;
        padding: 0.75rem 2rem !important;
        font-weight: 600 !important;
        transition: all 0.3s ease !important;
        height: 52px;
        margin-top: 1.5rem;
    }

    .stButton button:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 8px 25px rgba(0, 255, 136, 0.3) !important;
    }

    .stTextInput input, .stNumberInput input, .stSelectbox select {
        background: var(--bg-secondary) !important;
        border: 1px solid var(--border) !important;
        border-radius: 12px !important;
        color: var(--text-primary) !important;
        padding: 1rem 1.25rem !important;
    }

    .stTextInput input:focus, .stNumberInput input:focus, .stSelectbox select:focus {
        border-color: var(--accent-green) !important;
        box-shadow: 0 0 0 3px rgba(0, 255, 136, 0.1) !important;
    }

    [data-testid="metric-container"] {
        background: var(--bg-card) !important;
        border: 1px solid var(--border) !important;
        border-radius: 12px !important;
        padding: 1.5rem !important;
        border-top: 3px solid var(--accent-green) !important;
    }

    .main-header {
        font-size: 2.8rem;
        background: linear-gradient(45deg, var(--accent-green), var(--accent-green-dark));
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        margin-bottom: 1rem;
        font-weight: bold;
    }

    .metric-card {
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: 10px;
        padding: 1rem;
        border-left: 4px solid var(--accent-green);
        margin: 0.5rem 0;
    }

    .prediction-positive {
        color: var(--positive);
        font-weight: bold;
        font-size: 1.2rem;
    }

    .prediction-negative {
        color: var(--negative);
        font-weight: bold;
        font-size: 1.2rem;
    }

    .confidence-high {
        color: var(--positive);
        font-weight: bold;
    }

    .confidence-medium {
        color: #FFA500;
        font-weight: bold;
    }

    .confidence-low {
        color: var(--negative);
        font-weight: bold;
    }

    .section-title {
        background: linear-gradient(45deg, var(--accent-green), var(--accent-green-dark));
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: bold;
        margin-bottom: 1rem;
    }

    .info-box {
        background: rgba(0, 255, 136, 0.1);
        padding: 2rem;
        border-radius: 12px;
        border-left: 4px solid #00ff88;
        margin: 2rem 0;
    }
</style>
""", unsafe_allow_html=True)

class UniversalPatternAnalyzer:
    def __init__(self):
        self.data_cache = {}
    
    def get_asset_data(self, symbol, period='1y', interval="1h"):
        """Получение данных любого актива с автоматическим определением типа"""
        cache_key = f"{symbol}_{period}_{interval}"
        if cache_key not in self.data_cache:
            try:
                # Пробуем разные форматы для разных типов активов
                symbol_variants = self._generate_symbol_variants(symbol)
                
                data = None
                used_symbol = None
                
                for symbol_var in symbol_variants:
                    try:
                        ticker = yf.Ticker(symbol_var)
                        
                        # Для минутных данных используем период 7d с интервалом 1m
                        if interval == "1m":
                            hist = ticker.history(period="7d", interval="1m")
                        else:
                            hist = ticker.history(period=period, interval=interval)
                        
                        if not hist.empty and len(hist) > 1:
                            hist.index = hist.index.tz_localize(None)
                            data = hist
                            used_symbol = symbol_var
                            break
                    except Exception as e:
                        continue
                
                if data is None:
                    st.error(f"❌ Не удалось загрузить данные для '{symbol}'. Попробуйте другой символ.")
                    return None, None
                
                # Определяем тип актива
                asset_type = self._detect_asset_type(symbol, used_symbol)
                st.success(f"✅ Загружены данные: {asset_type} - {used_symbol}")
                
                self.data_cache[cache_key] = (data, asset_type)
            except Exception as e:
                st.error(f"Ошибка загрузки данных: {e}")
                return None, None
        return self.data_cache[cache_key]
    
    def _generate_symbol_variants(self, symbol):
        """Генерация вариантов символов для разных типов активов"""
        symbol_clean = symbol.upper().strip()
        variants = []
        
        # Криптовалюты
        variants.extend([
            f"{symbol_clean}-USD",
            f"{symbol_clean}USD",
            f"{symbol_clean}-USDT", 
            f"{symbol_clean}USDT",
            f"{symbol_clean}-BUSD",
            f"{symbol_clean}BUSD",
            symbol_clean  # Прямой символ для некоторых крипт
        ])
        
        # Акции (добавляем суффиксы для разных бирж)
        variants.extend([
            symbol_clean,  # Прямой символ
            f"{symbol_clean}.AX",  # Австралия
            f"{symbol_clean}.TO",  # Канада
            f"{symbol_clean}.L",   # Лондон
            f"{symbol_clean}.PA",  # Париж
            f"{symbol_clean}.DE",  # Германия
            f"{symbol_clean}.AS",  # Амстердам
            f"{symbol_clean}.MI",  # Милан
            f"{symbol_clean}.SW",  # Швейцария
            f"{symbol_clean}.BK",  # Бангкок
            f"{symbol_clean}.KS",  # Корея
            f"{symbol_clean}.KQ",  # Корея (KOSDAQ)
            f"{symbol_clean}.T",   # Токио
            f"{symbol_clean}.TA",  # Тель-Авив
            f"{symbol_clean}.V",   # Ванкувер
            f"{symbol_clean}.SR",  # Саудовская Аравия
            f"{symbol_clean}.SI",  # Сингапур
            f"{symbol_clean}.HK",  # Гонконг
            f"{symbol_clean}.SS",  # Шанхай
            f"{symbol_clean}.SZ",  # Шэньчжэнь
            f"{symbol_clean}.BO",  # Бомбей
            f"{symbol_clean}.NS",  # NSE Индия
        ])
        
        # Индексы
        variants.extend([
            f"^{symbol_clean}",  # Индексы (^GSPC, ^DJI, etc)
            symbol_clean
        ])
        
        # Форекс
        variants.extend([
            f"{symbol_clean}=X",  # Forex pairs
            symbol_clean
        ])
        
        # ETF и фонды
        variants.extend([
            symbol_clean,
            f"{symbol_clean}.ETF"
        ])
        
        return list(set(variants))  # Убираем дубликаты
    
    def _detect_asset_type(self, original_symbol, used_symbol):
        """Определение типа актива на основе символа"""
        symbol = original_symbol.upper()
        used = used_symbol.upper()
        
        # Криптовалюты
        crypto_keywords = ['USD', 'USDT', 'BUSD', 'EUR', 'GBP', 'JPY']
        if any(keyword in used for keyword in crypto_keywords) or symbol in ['BTC', 'ETH', 'XRP', 'ADA', 'DOT', 'SOL', 'DOGE', 'LTC', 'BNB']:
            return "Криптовалюта"
        
        # Индексы
        if used.startswith('^'):
            return "Индекс"
        
        # Форекс
        if '=X' in used:
            return "Форекс"
        
        # Акции по известным символам
        stocks = {
            'TSLA': 'Акция (Tesla)', 'AAPL': 'Акция (Apple)', 'GOOGL': 'Акция (Google)', 
            'MSFT': 'Акция (Microsoft)', 'AMZN': 'Акция (Amazon)', 'META': 'Акция (Meta)',
            'NVDA': 'Акция (NVIDIA)', 'JPM': 'Акция (JPMorgan)', 'JNJ': 'Акция (Johnson & Johnson)',
            'V': 'Акция (Visa)', 'PG': 'Акция (Procter & Gamble)', 'UNH': 'Акция (UnitedHealth)',
            'HD': 'Акция (Home Depot)', 'PYPL': 'Акция (PayPal)', 'NFLX': 'Акция (Netflix)',
            'DIS': 'Акция (Disney)', 'ADBE': 'Акция (Adobe)', 'CRM': 'Акция (Salesforce)',
            'INTC': 'Акция (Intel)', 'CSCO': 'Акция (Cisco)', 'PFE': 'Акция (Pfizer)',
            'T': 'Акция (AT&T)', 'VZ': 'Акция (Verizon)', 'WMT': 'Акция (Walmart)',
            'KO': 'Акция (Coca-Cola)', 'PEP': 'Акция (Pepsi)', 'MCD': 'Акция (McDonald\'s)',
            'NKE': 'Акция (Nike)', 'SBUX': 'Акция (Starbucks)', 'BA': 'Акция (Boeing)',
            'CAT': 'Акция (Caterpillar)', 'MMM': 'Акция (3M)', 'IBM': 'Акция (IBM)',
            'GE': 'Акция (General Electric)', 'F': 'Акция (Ford)', 'GM': 'Акция (General Motors)',
            'XOM': 'Акция (Exxon)', 'CVX': 'Акция (Chevron)', 'COP': 'Акция (ConocoPhillips)',
            'SLB': 'Акция (Schlumberger)', 'BP': 'Акция (BP)', 'TOT': 'Акция (Total)',
            'RY': 'Акция (Royal Bank)', 'TD': 'Акция (TD Bank)', 'BNS': 'Акция (Scotiabank)',
            'BMO': 'Акция (Bank of Montreal)', 'CM': 'Акция (CIBC)', 'SHOP': 'Акция (Shopify)',
            'ABNB': 'Акция (Airbnb)', 'UBER': 'Акция (Uber)', 'LYFT': 'Акция (Lyft)',
            'SNAP': 'Акция (Snap)', 'TWTR': 'Акция (Twitter)', 'SPOT': 'Акция (Spotify)',
            'SQ': 'Акция (Square)', 'COIN': 'Акция (Coinbase)', 'HOOD': 'Акция (Robinhood)'
        }
        
        if symbol in stocks:
            return stocks[symbol]
        
        # Определяем по суффиксам бирж
        exchange_suffixes = {
            '.AX': ' (Австралия)', '.TO': ' (Канада)', '.L': ' (Лондон)', 
            '.PA': ' (Париж)', '.DE': ' (Германия)', '.AS': ' (Амстердам)',
            '.MI': ' (Милан)', '.SW': ' (Швейцария)', '.BK': ' (Бангкок)',
            '.KS': ' (Корея)', '.KQ': ' (KOSDAQ)', '.T': ' (Токио)',
            '.TA': ' (Тель-Авив)', '.V': ' (Ванкувер)', '.SR': ' (Саудовская Аравия)',
            '.SI': ' (Сингапур)', '.HK': ' (Гонконг)', '.SS': ' (Шанхай)',
            '.SZ': ' (Шэньчжэнь)', '.BO': ' (Бомбей)', '.NS': ' (NSE Индия)'
        }
        
        for suffix, exchange in exchange_suffixes.items():
            if used.endswith(suffix):
                return f"Акция{exchange}"
        
        return "Актив"
    
    def get_current_period_data(self, data, period_length, time_frame):
        """Получение данных за текущий период с поддержкой минут"""
        if data is None or len(data) == 0:
            return None
        
        end_date = datetime.now()
        
        if time_frame.upper() == "MINUTES":
            minutes_back = period_length
            start_date = end_date - timedelta(minutes=minutes_back)
        elif time_frame.upper() == "HOURS":
            hours_back = period_length
            start_date = end_date - timedelta(hours=hours_back)
        elif time_frame.upper() == "DAYS":
            days_back = period_length
            start_date = end_date - timedelta(days=days_back)
        else:
            hours_back = period_length
            start_date = end_date - timedelta(hours=hours_back)
        
        current_data = data[data.index >= start_date]
        
        # Для очень коротких периодов берем последние N записей
        if len(current_data) < 2:
            current_data = data.tail(max(period_length, 2))
            
        return current_data
    
    def normalize_pattern(self, pattern):
        """Нормализация паттерна для сравнения"""
        if len(pattern) == 0:
            return pattern
        pattern_array = np.array(pattern)
        normalized = (pattern_array - pattern_array.min()) / (pattern_array.max() - pattern_array.min() + 1e-8)
        return normalized.tolist()
    
    def calculate_similarity(self, pattern1, pattern2):
        """Вычисление схожести двух паттернов"""
        if len(pattern1) != len(pattern2) or len(pattern1) == 0:
            return 0
        
        norm1 = self.normalize_pattern(pattern1)
        norm2 = self.normalize_pattern(pattern2)
        
        correlation = np.corrcoef(norm1, norm2)[0,1]
        if np.isnan(correlation):
            correlation = 0
        
        distance = np.linalg.norm(np.array(norm1) - np.array(norm2))
        similarity = (correlation + 1) / 2 - (distance / len(pattern1))
        return max(0, similarity)
    
    def find_similar_patterns(self, current_pattern, full_data, top_n=5):
        """Поиск похожих паттернов во всей истории"""
        if len(current_pattern) < 2:
            return []
        
        current_prices = current_pattern['Close'].tolist()
        similarities = []
        window_size = len(current_prices)
        
        # Для коротких периодов увеличиваем шаг поиска для производительности
        step_size = max(1, window_size // 5)
        
        for i in range(0, len(full_data) - window_size - 1, step_size):
            historical_window = full_data.iloc[i:i + window_size]
            
            # Пропускаем окна с недостаточным количеством данных
            if len(historical_window) < window_size:
                continue
                
            historical_prices = historical_window['Close'].tolist()
            
            similarity_score = self.calculate_similarity(current_prices, historical_prices)
            
            if similarity_score > 0.4:  # Снизим порог для коротких периодов
                similarities.append({
                    'start_index': i,
                    'end_index': i + window_size,
                    'score': similarity_score,
                    'data': historical_window,
                    'future_data': full_data.iloc[i + window_size:i + window_size + min(window_size, 24)] if i + window_size + min(window_size, 24) <= len(full_data) else None
                })
        
        similarities.sort(key=lambda x: x['score'], reverse=True)
        return similarities[:top_n]
    
    def analyze_and_predict(self, current_data, similar_patterns):
        """Анализ и прогнозирование на основе похожих паттернов"""
        if not similar_patterns:
            return 0.3, "Недостаточно данных для анализа", "Нет похожих исторических паттернов"
        
        predictions = []
        confidence_factors = []
        
        for pattern in similar_patterns:
            if pattern['future_data'] is not None and len(pattern['future_data']) > 0:
                pattern_end_price = pattern['data']['Close'].iloc[-1]
                future_start_price = pattern['future_data']['Close'].iloc[0]
                
                price_change = (future_start_price - pattern_end_price) / pattern_end_price
                predictions.append(price_change)
                confidence_factors.append(pattern['score'])
        
        if not predictions:
            return 0.3, "Недостаточно исторических данных", "Нет данных о будущем поведении после похожих паттернов"
        
        weighted_prediction = np.average(predictions, weights=confidence_factors)
        avg_confidence = np.mean(confidence_factors)
        confidence_percentage = min(avg_confidence * 100, 95)
        
        if weighted_prediction > 0.005:
            direction = "📈 ВОСХОДЯЩИЙ ТРЕНД"
            action = "ПОКУПКА"
        elif weighted_prediction < -0.005:
            direction = "📉 НИСХОДЯЩИЙ ТРЕНД" 
            action = "ПРОДАЖА"
        else:
            direction = "➡️ БОКОВОЙ ТРЕНД"
            action = "УДЕРЖАНИЕ"
        
        prediction_text = f"{direction} | РЕКОМЕНДАЦИЯ: {action}"
        analysis_details = f"На основе {len(similar_patterns)} похожих исторических паттернов"
        
        return confidence_percentage / 100, prediction_text, analysis_details

    def create_prediction_chart(self, current_data, similar_patterns, prediction_steps=10):
        """Создание графика с прогнозом на основе исторических паттернов"""
        if not similar_patterns or len(current_data) < 2:
            return None
        
        # Собираем все будущие движения из похожих паттернов
        future_movements = []
        weights = []
        
        for pattern in similar_patterns:
            if pattern['future_data'] is not None and len(pattern['future_data']) > 0:
                # Берем только первые prediction_steps будущих точек
                future_data = pattern['future_data'].head(prediction_steps)
                if len(future_data) > 0:
                    # Нормализуем будущее движение относительно последней цены паттерна
                    pattern_end_price = pattern['data']['Close'].iloc[-1]
                    normalized_future = (future_data['Close'] - pattern_end_price) / pattern_end_price
                    future_movements.append(normalized_future.values)
                    weights.append(pattern['score'])
        
        if not future_movements:
            return None
        
        # Взвешенное среднее будущих движений
        min_length = min(len(movement) for movement in future_movements)
        truncated_movements = [movement[:min_length] for movement in future_movements]
        
        weighted_avg_movement = np.average(truncated_movements, axis=0, weights=weights[:len(truncated_movements)])
        
        # Создаем прогноз на основе среднего движения
        last_price = current_data['Close'].iloc[-1]
        forecast_prices = [last_price * (1 + move) for move in weighted_avg_movement]
        
        # Создаем временные метки для прогноза
        last_timestamp = current_data.index[-1]
        if len(current_data) > 1:
            time_diff = current_data.index[-1] - current_data.index[-2]
        else:
            time_diff = timedelta(minutes=1)  # fallback
            
        forecast_dates = [last_timestamp + (i + 1) * time_diff for i in range(len(forecast_prices))]
        
        return forecast_dates, forecast_prices, weighted_avg_movement

def create_candlestick_chart(data, title, height=400):
    """Создание свечного графика с черно-зеленой темой"""
    if data is None or len(data) == 0:
        return go.Figure()
    
    increasing_color = '#00ff88'
    decreasing_color = '#ff4444'
    
    fig = go.Figure(data=[go.Candlestick(
        x=data.index,
        open=data['Open'],
        high=data['High'],
        low=data['Low'],
        close=data['Close'],
        increasing_fillcolor=increasing_color,
        increasing_line_color=increasing_color,
        decreasing_fillcolor=decreasing_color,
        decreasing_line_color=decreasing_color,
        name=title
    )])
    
    fig.update_layout(
        title=dict(text=title, x=0.5, xanchor='center', font=dict(color='white')),
        xaxis_title='Время',
        yaxis_title='Цена (USD)',
        template='plotly_dark',
        height=height,
        margin=dict(l=20, r=20, t=40, b=20),
        plot_bgcolor='rgba(0,0,0,0)',
        paper_bgcolor='rgba(0,0,0,0)',
        font=dict(color='white'),
        xaxis=dict(gridcolor='rgba(255,255,255,0.1)'),
        yaxis=dict(gridcolor='rgba(255,255,255,0.1)')
    )
    
    return fig

def create_prediction_chart_combined(current_data, forecast_dates, forecast_prices, similarity_scores, title):
    """Создание комбинированного графика с историей и прогнозом"""
    if current_data is None or forecast_dates is None:
        return go.Figure()
    
    fig = go.Figure()
    
    # Добавляем свечи для исторических данных
    fig.add_trace(go.Candlestick(
        x=current_data.index,
        open=current_data['Open'],
        high=current_data['High'],
        low=current_data['Low'],
        close=current_data['Close'],
        increasing_fillcolor='#00ff88',
        increasing_line_color='#00ff88',
        decreasing_fillcolor='#ff4444',
        decreasing_line_color='#ff4444',
        name="Исторические данные"
    ))
    
    # Добавляем линию прогноза
    if forecast_dates and forecast_prices:
        # Соединяем последнюю точку исторических данных с первой точкой прогноза
        connection_x = [current_data.index[-1], forecast_dates[0]]
        connection_y = [current_data['Close'].iloc[-1], forecast_prices[0]]
        
        fig.add_trace(go.Scatter(
            x=connection_x,
            y=connection_y,
            mode='lines',
            line=dict(color='#00ff88', width=2, dash='dot'),
            name="Переход к прогнозу"
        ))
        
        # Линия прогноза
        fig.add_trace(go.Scatter(
            x=forecast_dates,
            y=forecast_prices,
            mode='lines+markers',
            line=dict(color='#FFA500', width=3),
            marker=dict(size=6, color='#FFA500'),
            name="Прогноз AI",
            hovertemplate='<b>Прогноз</b><br>Время: %{x}<br>Цена: $%{y:.2f}<extra></extra>'
        ))
        
        # Область уверенности прогноза (полупрозрачная)
        avg_similarity = np.mean(similarity_scores) if similarity_scores else 0
        confidence_range = avg_similarity * 0.1  # 10% от средней схожести как диапазон
        
        upper_bound = [price * (1 + confidence_range) for price in forecast_prices]
        lower_bound = [price * (1 - confidence_range) for price in forecast_prices]
        
        fig.add_trace(go.Scatter(
            x=forecast_dates + forecast_dates[::-1],
            y=upper_bound + lower_bound[::-1],
            fill='toself',
            fillcolor='rgba(255, 165, 0, 0.2)',
            line=dict(color='rgba(255, 165, 0, 0)'),
            name=f"Область уверенности ({avg_similarity:.1%})"
        ))
    
    fig.update_layout(
        title=dict(text=title, x=0.5, xanchor='center', font=dict(color='white', size=16)),
        xaxis_title='Время',
        yaxis_title='Цена (USD)',
        template='plotly_dark',
        height=500,
        margin=dict(l=20, r=20, t=50, b=20),
        plot_bgcolor='rgba(0,0,0,0)',
        paper_bgcolor='rgba(0,0,0,0)',
        font=dict(color='white'),
        xaxis=dict(gridcolor='rgba(255,255,255,0.1)'),
        yaxis=dict(gridcolor='rgba(255,255,255,0.1)'),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        )
    )
    
    return fig

# ЗАГОЛОВОК
st.markdown('<div class="main-header">🚀 UNIVERSAL PATTERN FINDER - AI ANALYSIS</div>', unsafe_allow_html=True)
st.markdown("---")

# ИНИЦИАЛИЗАЦИЯ АНАЛИЗАТОРА
analyzer = UniversalPatternAnalyzer()

# ПАНЕЛЬ УПРАВЛЕНИЯ - ВСЕ В ОДНОЙ СТРОКЕ
col1, col2, col3, col4, col5 = st.columns([2, 1, 1, 1, 1.5])

with col1:
    asset_symbol = st.text_input(
        "ASSET SYMBOL", 
        value="TSLA",
        placeholder="Введите символ (BTC, TSLA, AAPL, GOLD, EURUSD, ^GSPC, etc)"
    )

with col2:
    period_length = st.number_input(
        "PERIOD LENGTH", 
        min_value=1, 
        max_value=300,
        value=5,
        step=1
    )

with col3:
    time_frame = st.selectbox(
        "TIME FRAME", 
        ["MINUTES", "HOURS", "DAYS"],
        index=0
    )

with col4:
    st.markdown("<div style='margin-top: 1.5rem;'></div>", unsafe_allow_html=True)
    analyze_btn = st.button("🎯 ANALYZE PATTERNS")

with col5:
    st.markdown("""
    <div style='margin-top: 1.5rem; padding: 0.5rem; background: rgba(0, 255, 136, 0.1); border-radius: 8px; border-left: 3px solid #00ff88;'>
    <small>💡 Поддерживаются: Криптовалюты, Акции, Индексы, Форекс, ETF и другие активы</small>
    </div>
    """, unsafe_allow_html=True)

# ОСНОВНОЙ АНАЛИЗ
if analyze_btn:
    with st.spinner("🔄 ЗАГРУЗКА ДАННЫХ И АНАЛИЗ..."):
        
        if not asset_symbol.strip():
            st.error("❌ Пожалуйста, введите символ актива")
            st.stop()
        
        # ВЫБОР ИНТЕРВАЛА В ЗАВИСИМОСТИ ОТ ТАЙМФРЕЙМА
        if time_frame == "MINUTES":
            interval = "1m"
            data_period = "7d"  # Для минутных данных берем только 7 дней
        elif time_frame == "HOURS":
            interval = "1h"
            data_period = "1y"
        else:  # DAYS
            interval = "1d"
            data_period = "2y"
        
        # ЗАГРУЗКА ДАННЫХ
        asset_data, asset_type = analyzer.get_asset_data(asset_symbol.upper(), period=data_period, interval=interval)
        
        if asset_data is None or asset_data.empty:
            st.error("❌ ОШИБКА: Не удалось загрузить данные. Проверьте символ актива.")
        else:
            # ПОЛУЧЕНИЕ ТЕКУЩЕГО ПЕРИОДА
            current_period_data = analyzer.get_current_period_data(
                asset_data, period_length, time_frame
            )
            
            if current_period_data is None or len(current_period_data) < 2:
                st.warning(f"⚠️ ВНИМАНИЕ: Недостаточно данных за выбранный период. Попробуйте увеличить период или изменить таймфрейм.")
            else:
                st.success(f"✅ ДАННЫЕ ЗАГРУЖЕНЫ: {asset_type} | Период: {period_length} {time_frame} | Свечей: {len(current_period_data)}")
                
                # ПОИСК ПОХОЖИХ ПАТТЕРНОВ
                similar_patterns = analyzer.find_similar_patterns(current_period_data, asset_data)
                
                # ПРОГНОЗИРОВАНИЕ
                confidence, prediction, analysis_details = analyzer.analyze_and_predict(
                    current_period_data, similar_patterns
                )
                
                # СОЗДАНИЕ ПРОГНОЗА ДЛЯ ГРАФИКА
                forecast_data = None
                if similar_patterns:
                    forecast_result = analyzer.create_prediction_chart(current_period_data, similar_patterns)
                    if forecast_result:
                        forecast_dates, forecast_prices, forecast_movements = forecast_result
                        similarity_scores = [pattern['score'] for pattern in similar_patterns]
                        forecast_data = (forecast_dates, forecast_prices, similarity_scores)
                
                # ОТОБРАЖЕНИЕ РЕЗУЛЬТАТОВ
                st.markdown("---")
                
                # РЕЗЮМЕ АНАЛИЗА
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.metric("ТИП АКТИВА", asset_type, f"{period_length} {time_frame}")
                
                with col2:
                    current_price = current_period_data['Close'].iloc[-1] if len(current_period_data) > 0 else 0
                    st.metric("ТЕКУЩАЯ ЦЕНА", f"${current_price:,.2f}", "LIVE")
                
                with col3:
                    st.metric("НАЙДЕНО ПАТТЕРНОВ", len(similar_patterns), "исторических")
                
                with col4:
                    confidence_class = "confidence-high" if confidence > 0.7 else "confidence-medium" if confidence > 0.5 else "confidence-low"
                    st.markdown(f'<div class="{confidence_class}" style="font-size: 1.5rem; text-align: center;">УВЕРЕННОСТЬ: {confidence:.1%}</div>', unsafe_allow_html=True)
                
                st.markdown("---")
                
                # ГРАФИК 1: ТЕКУЩИЙ ПЕРИОД - СВЕЧНОЙ
                st.markdown(f'<div class="section-title">📈 ТЕКУЩИЙ ПЕРИОД ({asset_type})</div>', unsafe_allow_html=True)
                if len(current_period_data) > 0:
                    st.markdown(f"**От:** {current_period_data.index[0].strftime('%Y-%m-%d %H:%M')} **До:** {current_period_data.index[-1].strftime('%Y-%m-%d %H:%M')}")
                    st.markdown(f"**Количество свечей:** {len(current_period_data)}")
                
                fig_current = create_candlestick_chart(
                    current_period_data, 
                    f"{asset_symbol.upper()} - Текущий период ({period_length} {time_frame})",
                    height=500
                )
                st.plotly_chart(fig_current, use_container_width=True)
                
                # ГРАФИК 2: ПОХОЖИЕ ИСТОРИЧЕСКИЕ ПАТТЕРНЫ - СВЕЧНЫЕ
                if similar_patterns:
                    st.markdown('<div class="section-title">🔍 ПОХОЖИЕ ИСТОРИЧЕСКИЕ ПАТТЕРНЫ</div>', unsafe_allow_html=True)
                    st.markdown(f"**Найдено {len(similar_patterns)} похожих паттернов за всю историю {asset_symbol.upper()}**")
                    
                    for i, pattern in enumerate(similar_patterns[:3]):
                        pattern_data = pattern['data']
                        similarity_score = pattern['score']
                        
                        col1, col2 = st.columns([3, 1])
                        
                        with col1:
                            fig_pattern = create_candlestick_chart(
                                pattern_data,
                                f"Исторический паттерн #{i+1} | Схожесть: {similarity_score:.2f}",
                                height=350
                            )
                            st.plotly_chart(fig_pattern, use_container_width=True)
                        
                        with col2:
                            st.markdown(f'<div class="metric-card">', unsafe_allow_html=True)
                            st.metric("СХОЖЕСТЬ", f"{similarity_score:.2f}")
                            st.metric("ПЕРИОД", f"{len(pattern_data)} свечей")
                            if len(pattern_data) > 0:
                                st.metric("ДАТА", pattern_data.index[0].strftime('%Y-%m-%d %H:%M'))
                            
                            if pattern['future_data'] is not None and len(pattern['future_data']) > 0:
                                future_change = ((pattern['future_data']['Close'].iloc[0] - pattern_data['Close'].iloc[-1]) / pattern_data['Close'].iloc[-1]) * 100
                                st.metric("ИСТОРИЧЕСКОЕ ИЗМЕНЕНИЕ", f"{future_change:+.1f}%")
                            st.markdown('</div>', unsafe_allow_html=True)
                        
                        st.markdown("---")
                
                # ГРАФИК 3: ПРОГНОЗ ТРЕНДА НА ОСНОВЕ ИСТОРИЧЕСКИХ ПАТТЕРНОВ
                if forecast_data:
                    st.markdown('<div class="section-title">🔮 ПРОГНОЗ ТРЕНДА НА ОСНОВЕ ИСТОРИЧЕСКИХ ПАТТЕРНОВ</div>', unsafe_allow_html=True)
                    
                    forecast_dates, forecast_prices, similarity_scores = forecast_data
                    
                    fig_prediction = create_prediction_chart_combined(
                        current_period_data,
                        forecast_dates,
                        forecast_prices,
                        similarity_scores,
                        f"{asset_symbol.upper()} - Прогноз на основе {len(similar_patterns)} исторических паттернов"
                    )
                    
                    st.plotly_chart(fig_prediction, use_container_width=True)
                    
                    # ИНФОРМАЦИЯ О ПРОГНОЗЕ
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        price_change = ((forecast_prices[-1] - current_period_data['Close'].iloc[-1]) / current_period_data['Close'].iloc[-1]) * 100
                        change_color = "var(--positive)" if price_change > 0 else "var(--negative)"
                        st.markdown(f"""
                        <div class="metric-card">
                            <h4>📊 Прогноз изменения</h4>
                            <div style="color: {change_color}; font-size: 1.5rem; font-weight: bold;">
                                {price_change:+.2f}%
                            </div>
                            <small>За {len(forecast_prices)} периодов</small>
                        </div>
                        """, unsafe_allow_html=True)
                    
                    with col2:
                        avg_similarity = np.mean(similarity_scores) if similarity_scores else 0
                        st.markdown(f"""
                        <div class="metric-card">
                            <h4>🎯 Качество прогноза</h4>
                            <div style="color: var(--accent-green); font-size: 1.5rem; font-weight: bold;">
                                {avg_similarity:.1%}
                            </div>
                            <small>Средняя схожесть паттернов</small>
                        </div>
                        """, unsafe_allow_html=True)
                    
                    with col3:
                        st.markdown(f"""
                        <div class="metric-card">
                            <h4>⏱️ Период прогноза</h4>
                            <div style="color: var(--text-primary); font-size: 1.5rem; font-weight: bold;">
                                {len(forecast_prices)} шагов
                            </div>
                            <small>На основе исторических данных</small>
                        </div>
                        """, unsafe_allow_html=True)
                    
                    st.markdown("---")
                else:
                    st.warning("⚠️ Не удалось построить прогноз. Недостаточно данных о будущем поведении исторических паттернов.")
                
                # ГРАФИК 4: ПРОГНОЗ И АНАЛИЗ
                st.markdown('<div class="section-title">🎯 ПРОГНОЗ И АНАЛИЗ</div>', unsafe_allow_html=True)
                
                col1, col2 = st.columns([2, 1])
                
                with col1:
                    # ИНДИКАТОР УВЕРЕННОСТИ
                    fig_gauge = go.Figure(go.Indicator(
                        mode="gauge+number+delta",
                        value=confidence * 100,
                        domain={'x': [0, 1], 'y': [0, 1]},
                        title={'text': "УВЕРЕННОСТЬ ПРОГНОЗА", 'font': {'size': 20}},
                        gauge={
                            'axis': {'range': [None, 100], 'tickwidth': 1},
                            'bar': {'color': "#00ff88"},
                            'bgcolor': "white",
                            'borderwidth': 2,
                            'bordercolor': "gray",
                            'steps': [
                                {'range': [0, 30], 'color': '#ff4444'},
                                {'range': [30, 70], 'color': '#FFA500'},
                                {'range': [70, 100], 'color': '#00ff88'}
                            ],
                            'threshold': {
                                'line': {'color': "black", 'width': 4},
                                'thickness': 0.75,
                                'value': confidence * 100
                            }
                        }
                    ))
                    
                    fig_gauge.update_layout(
                        height=300,
                        margin=dict(l=20, r=20, t=50, b=20),
                        font={'color': "white", 'family': "Arial"},
                        paper_bgcolor='rgba(0,0,0,0)',
                        plot_bgcolor='rgba(0,0,0,0)'
                    )
                    st.plotly_chart(fig_gauge, use_container_width=True)
                
                with col2:
                    st.markdown('<div class="metric-card">', unsafe_allow_html=True)
                    st.markdown('<div class="section-title">📊 РЕЗУЛЬТАТЫ</div>', unsafe_allow_html=True)
                    
                    prediction_class = "prediction-positive" if "ВОСХОДЯЩИЙ" in prediction else "prediction-negative" if "НИСХОДЯЩИЙ" in prediction else ""
                    st.markdown(f'<div class="{prediction_class}">{prediction}</div>', unsafe_allow_html=True)
                    
                    confidence_class = "confidence-high" if confidence > 0.7 else "confidence-medium" if confidence > 0.5 else "confidence-low"
                    st.markdown(f'<div class="{confidence_class}">УВЕРЕННОСТЬ: {confidence:.1%}</div>', unsafe_allow_html=True)
                    
                    st.metric("АНАЛИЗ ПАТТЕРНОВ", len(similar_patterns))
                    st.metric("ПЕРИОД АНАЛИЗА", f"{period_length} {time_frame}")
                    
                    st.markdown("---")
                    st.info(f"**Анализ:** {analysis_details}")
                    st.markdown('</div>', unsafe_allow_html=True)

# ИНФОРМАЦИЯ ДЛЯ ПОЛЬЗОВАТЕЛЯ
else:
    st.markdown("""
    <div class="info-box">
    <h3 style='color: #00ff88; margin-bottom: 1rem;'>🎯 КАК РАБОТАЕТ АНАЛИЗАТОР:</h3>
    
    **1. 📈 ТЕКУЩИЙ ПЕРИОД:** 
    - Система берет ВЫБРАННЫЙ вами период (от 1 минуты до 5 часов)
    - Показывает реальные свечные графики за этот период
    - Система проходит по ВСЕЙ истории актива
    - Отсчет идет от ТЕКУЩЕГО момента назад
    
    **2. 🔍 ИСТОРИЧЕСКИЕ ПАТТЕРНЫ:**
    - Ищет ПЕРИОДЫ, максимально похожие на ваш текущий период
    - Показывает ТОП-3 самых похожих исторических паттерна
    
    **3. 🔮 ПРОГНОЗ ТРЕНДА:**
    - Анализирует что происходило ПОСЛЕ похожих паттернов в прошлом
    - Строит прогноз на основе среднего движения исторических паттернов
    - Показывает область уверенности прогноза
    
    **4. 🎯 РЕКОМЕНДАЦИИ:**
    - Дает прогноз с процентом уверенности
    - Показывает рекомендацию по действию
    
    **⚡ ПОДДЕРЖИВАЕМЫЕ АКТИВЫ:**
    - **Криптовалюты:** BTC, ETH, ADA, SOL, XRP, DOGE и другие
    - **Акции:** TSLA, AAPL, GOOGL, MSFT, AMZN, META и другие
    - **Индексы:** ^GSPC (S&P 500), ^DJI (Dow Jones), ^IXIC (NASDAQ)
    - **Форекс:** EURUSD, GBPUSD, USDJPY и другие пары
    - **ETF:** SPY, QQQ, GLD и другие фонды
    - **И многое другое!**
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("---")
    st.markdown('<div class="section-title">👆 ВВЕДИТЕ СИМВОЛ АКТИВА И НАЖМИТЕ "ANALYZE PATTERNS" ДЛЯ ЗАПУСКА АНАЛИЗА</div>', unsafe_allow_html=True)

st.markdown("---")
st.markdown(
    "<div style='text-align: center; color: #666; padding: 2rem;'>"
    "🔮 Universal Pattern Finder | AI Analysis | Stocks, Crypto, Forex, Indices | All Markets Supported"
    "</div>", 
    unsafe_allow_html=True
)