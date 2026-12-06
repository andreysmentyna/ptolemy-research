"""Геометрическая лаборатория: веб-версия исследовательского проекта.

Шесть разделов:
1. Визуальное доказательство теоремы Птолемея — анимация трёх масштабированных треугольников.
2. Теорема Птолемея.
3. Неравенство Птолемея.
4. Перемещение четвёртой вершины и график Δ(x_D).
5. Теорема Пифагора как частный случай.
6. Геометрические выводы формул синуса суммы и разности.

Локальный запуск: python -m streamlit run app.py
Облачный запуск: Streamlit Community Cloud.
"""

# math и random — стандартные средства Python для геометрических вычислений.
import math
import random

# Streamlit создаёт браузерный интерфейс; Plotly рисует интерактивные фигуры.
import streamlit as st
import plotly.graph_objects as go


# ============================================================
# 1. ОБЩИЕ МАТЕМАТИЧЕСКИЕ ФУНКЦИИ
# ============================================================

def distance(p, q):
    """Расстояние между точками p=(x1,y1), q=(x2,y2)."""
    return math.hypot(q[0] - p[0], q[1] - p[1])


def cross_product(o, a, b):
    """Знак векторного произведения OA x OB определяет направление поворота."""
    return ((a[0] - o[0]) * (b[1] - o[1])
            - (a[1] - o[1]) * (b[0] - o[0]))


def convex_hull_indices(points):
    """Индексы вершин выпуклой оболочки в порядке обхода.

    Алгоритм монотонной цепи нужен, чтобы не применять критерий Птолемея
    к четырём точкам, одна из которых находится внутри треугольника остальных.
    """
    if len(set(points)) != len(points):
        return []  # совпадающие точки не являются четырьмя разными вершинами

    ids = sorted(range(len(points)), key=lambda i: (points[i][0], points[i][1]))
    eps = 1e-12

    lower = []
    for i in ids:
        # Убираем последнюю точку, если поворот не является строгим левым.
        while (len(lower) >= 2 and
               cross_product(points[lower[-2]], points[lower[-1]], points[i]) <= eps):
            lower.pop()
        lower.append(i)

    upper = []
    for i in reversed(ids):
        while (len(upper) >= 2 and
               cross_product(points[upper[-2]], points[upper[-1]], points[i]) <= eps):
            upper.pop()
        upper.append(i)

    # Последняя точка каждой цепи повторяет первую точку другой цепи.
    return lower[:-1] + upper[:-1]


def ptolemy_data(ordered_points):
    """Вычисляет четыре стороны, две диагонали и Δ для выпуклого ABCD.

    Δ = AB*CD + BC*DA - AC*BD >= 0.
    Равенство выполняется тогда и только тогда, когда ABCD вписан.
    """
    a, b, c, d = ordered_points
    ab, bc, cd, da = distance(a, b), distance(b, c), distance(c, d), distance(d, a)
    ac, bd = distance(a, c), distance(b, d)
    left = ac * bd
    right = ab * cd + bc * da
    delta = right - left
    tolerance = 1e-9 * max(1.0, abs(left), abs(right))
    return {
        "sides": [ab, bc, cd, da],
        "diagonals": [ac, bd],
        "left": left,
        "right": right,
        "delta": delta,
        "tolerance": tolerance,
    }


def ptolemy_named(points, order):
    """То же вычисление, но с буквенными обозначениями исходных точек."""
    data = ptolemy_data([points[name] for name in order])
    data["order"] = order
    data["named_sides"] = [
        (order[0], order[1], data["sides"][0]),
        (order[1], order[2], data["sides"][1]),
        (order[2], order[3], data["sides"][2]),
        (order[3], order[0], data["sides"][3]),
    ]
    data["named_diagonals"] = [
        (order[0], order[2], data["diagonals"][0]),
        (order[1], order[3], data["diagonals"][1]),
    ]
    return data


def is_equality(data):
    """Проверка равенства с численным допуском для чисел float."""
    return abs(data["delta"]) <= data["tolerance"]


def circumcircle_three(a, b, c):
    """Центр и радиус окружности через три неколлинеарные точки."""
    x1, y1 = a
    x2, y2 = b
    x3, y3 = c
    den = 2 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    if abs(den) < 1e-10:
        return None
    s1, s2, s3 = x1*x1 + y1*y1, x2*x2 + y2*y2, x3*x3 + y3*y3
    ux = (s1*(y2-y3) + s2*(y3-y1) + s3*(y1-y2)) / den
    uy = (s1*(x3-x2) + s2*(x1-x3) + s3*(x2-x1)) / den
    center = (ux, uy)
    return center, distance(center, a)


# ============================================================
# 2. ОБЩИЕ ФУНКЦИИ ПОСТРОЕНИЯ ГРАФИКОВ
# ============================================================

def base_figure(title, height=560):
    """Создаёт чистый чертёж с равным масштабом по осям x и y."""
    fig = go.Figure()
    fig.update_layout(
        title=title,
        height=height,
        template="plotly_white",
        margin=dict(l=20, r=20, t=55, b=25),
        xaxis_title="x",
        yaxis_title="y",
        yaxis=dict(scaleanchor="x", scaleratio=1),
        legend=dict(orientation="h", y=1.02, x=0),
    )
    return fig


def add_circle(fig, center, radius, name="Окружность", color="#555555"):
    """Рисует окружность набором точек, соединённых линией."""
    angles = [2 * math.pi * i / 360 for i in range(361)]
    fig.add_trace(go.Scatter(
        x=[center[0] + radius * math.cos(t) for t in angles],
        y=[center[1] + radius * math.sin(t) for t in angles],
        mode="lines", name=name,
        line=dict(color=color, width=2), hoverinfo="skip",
    ))


def add_polygon(fig, points, order, name="Стороны", color="#1769AA", width=3, dash="solid"):
    """Соединяет вершины многоугольника в заданном порядке и замыкает контур."""
    if not order:
        return
    closed = list(order) + [order[0]]
    fig.add_trace(go.Scatter(
        x=[points[i][0] for i in closed],
        y=[points[i][1] for i in closed],
        mode="lines", name=name,
        line=dict(color=color, width=width, dash=dash),
        hoverinfo="skip",
    ))


def add_diagonals(fig, points, order):
    """Добавляет диагонали выпуклого четырёхугольника."""
    if len(order) != 4:
        return
    for i, j in ((order[0], order[2]), (order[1], order[3])):
        fig.add_trace(go.Scatter(
            x=[points[i][0], points[j][0]],
            y=[points[i][1], points[j][1]],
            mode="lines", showlegend=False,
            line=dict(color="#E38B25", width=2, dash="dash"),
            hoverinfo="skip",
        ))


def add_points(fig, points, names=("A", "B", "C", "D"), colors=None):
    """Отмечает вершины, подписывает их буквами и показывает координаты при наведении."""
    if colors is None:
        colors = ["#1769AA"] * len(names)
    for name, point, color in zip(names, points, colors):
        fig.add_trace(go.Scatter(
            x=[point[0]], y=[point[1]],
            mode="markers+text", text=[name], textposition="top center",
            marker=dict(size=11, color=color, line=dict(color="white", width=1)),
            showlegend=False,
            hovertemplate=f"<b>{name}</b><br>x=%{{x:.4f}}<br>y=%{{y:.4f}}<extra></extra>",
        ))


def show_plot(fig, key):
    """Показывает интерактивный Plotly-чертёж с масштабированием мышью."""
    st.plotly_chart(
        fig, width="stretch", key=key,
        config={"scrollZoom": True, "displaylogo": False,
                 "toImageButtonOptions": {"format": "png", "scale": 2}},
    )


def show_named_lengths(data):
    """Выводит стороны и диагонали с настоящими буквенными названиями."""
    st.markdown("**Стороны:**")
    for a, b, value in data["named_sides"]:
        st.write(f"{a}{b} = {value:.6f}")
    st.markdown("**Диагонали:**")
    for a, b, value in data["named_diagonals"]:
        st.write(f"{a}{b} = {value:.6f}")


def show_verdict(data):
    """Показывает обе части неравенства и поясняет геометрический результат."""
    c1, c2 = st.columns(2)
    c1.metric("Произведение диагоналей", f"{data['left']:.8f}")
    c2.metric("Сумма произведений сторон", f"{data['right']:.8f}")
    st.latex(r"\Delta=AB\cdot CD+BC\cdot DA-AC\cdot BD")
    st.write(f"Величина Δ = **{data['delta']:.3e}**.")
    if is_equality(data):
        st.success("Равенство Птолемея выполняется: четырёхугольник вписан в окружность.")
    elif data["delta"] > 0:
        st.info("Неравенство строгое (Δ > 0): четырёхугольник не является вписанным.")
    else:
        st.warning("Возникла численная аномалия. Повторите эксперимент.")


# ============================================================
# 3. РАЗДЕЛ 1. ТЕОРЕМА ПТОЛЕМЕЯ
# ============================================================

st.set_page_config(
    page_title="Геометрическая лаборатория — теорема Птолемея",
    page_icon="📐",
    layout="wide",
)

st.title("Геометрическая лаборатория")
st.markdown("### Теорема Птолемея и её математические следствия")
st.info(
    "Изменяйте параметры, создавайте новые геометрические конфигурации "
    "и проверяйте соотношения. Компьютерный эксперимент помогает исследовать "
    "закономерности, но не заменяет математическое доказательство."
)


def tab_theorem():
    """Строит четыре точки на окружности и проверяет теорему Птолемея."""
    st.subheader("Теорема Птолемея")
    st.latex(r"AC\cdot BD=AB\cdot CD+BC\cdot DA")

    left, right = st.columns([1, 2])
    with left:
        radius = st.slider("Радиус окружности", 1.0, 10.0, 5.0, 0.5, key="th_radius")
        if "th_angles" not in st.session_state:
            st.session_state.th_angles = [25, 112, 205, 310]
        if st.button("Построить новый четырёхугольник", key="th_new"):
            st.session_state.th_angles = sorted(random.sample(range(360), 4))

        # Каждая вершина задаётся параметрически: (R cos t, R sin t).
        points = [
            (radius * math.cos(math.radians(t)), radius * math.sin(math.radians(t)))
            for t in st.session_state.th_angles
        ]
        data = ptolemy_named(dict(zip("ABCD", points)), list("ABCD"))
        show_named_lengths(data)
        st.caption("Буквы A, B, C, D соответствуют порядку обхода окружности.")

    with right:
        fig = base_figure("Вписанный четырёхугольник")
        add_circle(fig, (0, 0), radius)
        add_polygon(fig, points, [0, 1, 2, 3])
        add_diagonals(fig, points, [0, 1, 2, 3])
        add_points(fig, points)
        show_plot(fig, "fig_theorem")

    show_verdict(data)


# ============================================================
# 4. РАЗДЕЛ 2. НЕРАВЕНСТВО ПТОЛЕМЕЯ
# ============================================================

def tab_inequality():
    """Сравнивает выпуклые вписанные и невписанные четырёхугольники."""
    st.subheader("Неравенство Птолемея")
    st.latex(r"AC\cdot BD\leq AB\cdot CD+BC\cdot DA")
    st.write("Равенство достигается тогда и только тогда, когда выпуклый четырёхугольник вписан.")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("Случайные точки плоскости", key="ineq_random"):
            st.session_state.ineq_points = [
                (random.uniform(-6, 6), random.uniform(-6, 6)) for _ in range(4)
            ]
            st.session_state.ineq_kind = "Случайные точки плоскости"
    with col2:
        if st.button("Четыре точки одной окружности", key="ineq_circle"):
            cx, cy, radius = random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(3, 5)
            angles = sorted(random.sample(range(360), 4))
            st.session_state.ineq_points = [
                (cx + radius * math.cos(math.radians(t)),
                 cy + radius * math.sin(math.radians(t))) for t in angles
            ]
            st.session_state.ineq_kind = "Точки одной окружности"

    if "ineq_points" not in st.session_state:
        st.session_state.ineq_points = [(-4, -2), (3, -3), (4, 3), (-2, 4)]
        st.session_state.ineq_kind = "Начальный пример"

    points = st.session_state.ineq_points
    names = list("ABCD")
    hull = convex_hull_indices(points)

    left, right = st.columns([1, 2])
    with left:
        st.write(f"**Набор:** {st.session_state.ineq_kind}")
        for name, point in zip(names, points):
            st.write(f"{name} = ({point[0]:.3f}; {point[1]:.3f})")
        if len(hull) == 4:
            order = [names[i] for i in hull]
            data = ptolemy_named(dict(zip(names, points)), order)
            st.write("**Порядок обхода:** " + " → ".join(order + [order[0]]))
            show_named_lengths(data)
        else:
            data = None
            st.warning(
                "Выпуклая оболочка содержит менее четырёх вершин. "
                "Одна точка находится внутри треугольника остальных "
                "или набор вырожден. Четыре различные точки одной окружности "
                "обязательно являются вершинами выпуклого четырёхугольника."
            )

    with right:
        fig = base_figure("Выпуклая оболочка четырёх точек")
        if len(hull) >= 2:
            add_polygon(fig, points, hull, "Выпуклая оболочка", "#7B2CBF", 3)
        if len(hull) == 4:
            add_diagonals(fig, points, hull)
        add_points(fig, points, colors=["#1769AA", "#1769AA", "#1769AA", "#C62828"])
        show_plot(fig, "fig_inequality")

    if data is not None:
        show_verdict(data)


# ============================================================
# 5. РАЗДЕЛ 3. ПЕРЕМЕЩЕНИЕ ВЕРШИНЫ D И ГРАФИК Δ(x_D)
# ============================================================

# Три фиксированные точки. Их описанная окружность используется в эксперименте.
MOVE_A = (-4.0, -2.0)
MOVE_B = (4.0, -2.0)
MOVE_C = (0.0, 4.0)


def moving_data(xd, yd):
    """Возвращает данные Птолемея для A, B, C и D либо None, если фигура невыпуклая."""
    points = [MOVE_A, MOVE_B, MOVE_C, (float(xd), float(yd))]
    hull = convex_hull_indices(points)
    if len(hull) != 4:
        return points, hull, None
    names = list("ABCD")
    order = [names[i] for i in hull]
    return points, hull, ptolemy_named(dict(zip(names, points)), order)


def snap_moving_point_to_circle():
    """Перемещает D на окружность ABC через callback Streamlit.

    Callback выполняется до повторного построения страницы, поэтому
    может безопасно изменить значения ползунков move_x и move_y.
    """
    circle = circumcircle_three(MOVE_A, MOVE_B, MOVE_C)
    if circle is None:
        return
    center, radius = circle
    current_y = float(st.session_state.get("move_y", -3.0))
    current_x = float(st.session_state.get("move_x", 3.0))

    # Пересекаем окружность с горизонтальной прямой y=current_y.
    # Из (x-cx)^2+(y-cy)^2=R^2 получаем x=cx±sqrt(R^2-(y-cy)^2).
    y0 = max(center[1]-radius+1e-5,
             min(center[1]+radius-1e-5, current_y))
    dx = math.sqrt(max(0.0, radius**2 - (y0-center[1])**2))
    candidates = [(center[0]-dx, y0), (center[0]+dx, y0)]

    # Выбираем точку, не совпадающую с A, B, C и создающую
    # выпуклый четырёхугольник с четырьмя вершинами.
    valid = []
    for candidate in candidates:
        trial = [MOVE_A, MOVE_B, MOVE_C, candidate]
        if candidate not in (MOVE_A, MOVE_B, MOVE_C) and len(convex_hull_indices(trial)) == 4:
            valid.append(candidate)

    if valid:
        chosen = min(valid, key=lambda p: distance(p, (current_x, current_y)))
        st.session_state.move_x = round(chosen[0], 2)
        st.session_state.move_y = round(chosen[1], 2)


def tab_moving():
    """Двигает D ползунками и показывает график Δ для текущей высоты y_D."""
    st.subheader("Перемещение четвёртой вершины")
    st.latex(r"\Delta=AB\cdot CD+BC\cdot DA-AC\cdot BD\geq 0")
    st.write(
        "A, B и C закреплены. Меняйте координаты D. "
        "График показывает Δ в зависимости от x_D при текущем y_D. "
        "На участках, где не образуется выпуклый четырёхугольник, график прерывается."
    )

    if "move_x" not in st.session_state:
        st.session_state.move_x = 3.0
    if "move_y" not in st.session_state:
        st.session_state.move_y = -3.0

    left, right = st.columns([1, 2])
    with left:
        xd = st.slider("Координата x точки D", -7.0, 7.0, step=0.05, key="move_x")
        yd = st.slider("Координата y точки D", -6.0, 6.0, step=0.05, key="move_y")

        # Callback обновляет координаты D до повторного отображения ползунков.
        st.button(
            "Поставить D на окружность через A, B и C",
            key="move_to_circle",
            on_click=snap_moving_point_to_circle,
        )

        points, hull, data = moving_data(xd, yd)
        if data is None:
            st.warning("Точки сейчас не образуют выпуклый четырёхугольник. Переместите D за пределы треугольника ABC.")
        else:
            order = data["order"]
            st.write("**Порядок обхода:** " + " → ".join(order + [order[0]]))
            show_named_lengths(data)
            st.write(f"**Δ = {data['delta']:.3e}**")
            if is_equality(data):
                st.success("Равенство выполняется: D лежит на окружности через A, B и C.")
            else:
                st.info("Неравенство строгое: D не лежит на окружности через A, B и C.")

    with right:
        fig = base_figure("Подвижная точка D")
        triangle = [MOVE_A, MOVE_B, MOVE_C]
        fig.add_trace(go.Scatter(
            x=[p[0] for p in triangle + [triangle[0]]],
            y=[p[1] for p in triangle + [triangle[0]]],
            mode="lines", name="Неподвижный треугольник ABC",
            line=dict(color="#999999", dash="dash", width=2),
        ))
        if len(hull) == 4:
            add_polygon(fig, points, hull, "Выпуклый четырёхугольник", "#7B2CBF", 3)
            add_diagonals(fig, points, hull)
        add_points(fig, points, colors=["#1769AA", "#1769AA", "#1769AA", "#C62828"])
        show_plot(fig, "fig_moving")

    # Рассчитываем Δ для ряда координат x при неизменном y_D.
    x_values = [round(-7 + 0.1*i, 2) for i in range(141)]
    delta_values = []
    for x_value in x_values:
        _, _, sample_data = moving_data(x_value, yd)
        if sample_data is None:
            delta_values.append(None)  # разрыв: условие выпуклости не выполнено
        elif abs(sample_data["delta"]) <= sample_data["tolerance"]:
            delta_values.append(0.0)
        else:
            delta_values.append(max(0.0, sample_data["delta"]))

    graph = go.Figure()
    graph.add_trace(go.Scatter(
        x=x_values, y=delta_values, mode="lines", name="Δ(x_D)",
        connectgaps=False, line=dict(color="#1769AA", width=2),
    ))
    if data is not None:
        graph.add_trace(go.Scatter(
            x=[xd], y=[max(0.0, data["delta"])], mode="markers",
            name="Текущее положение", marker=dict(color="#C62828", size=11),
        ))
    graph.update_layout(
        title=f"Δ(x_D) при y_D = {yd:.2f}",
        height=330, template="plotly_white",
        margin=dict(l=20, r=20, t=50, b=35),
        xaxis_title="Координата x_D", yaxis_title="Δ",
    )
    st.plotly_chart(graph, width="stretch", key="fig_delta_graph")


# ============================================================
# 6. РАЗДЕЛ 4. ПРЯМОУГОЛЬНИК И ТЕОРЕМА ПИФАГОРА
# ============================================================

def tab_pythagoras():
    """Показывает, как из Птолемея для прямоугольника получается Пифагор."""
    st.subheader("Теорема Пифагора как частный случай теоремы Птолемея")
    st.write("Прямоугольник является вписанным четырёхугольником, а его диагонали равны.")
    st.latex(r"AC\cdot BD=AB\cdot CD+BC\cdot DA")

    left, right = st.columns([1, 2])
    with left:
        a = st.slider("Сторона a", 1.0, 8.0, 4.0, 0.5, key="pyth_a")
        b = st.slider("Сторона b", 1.0, 8.0, 3.0, 0.5, key="pyth_b")
        d = math.hypot(a, b)
        st.write(f"AB = CD = a = **{a:.2f}**")
        st.write(f"BC = DA = b = **{b:.2f}**")
        st.write(f"AC = BD = d = **{d:.6f}**")
        st.markdown("**Подставляем в теорему Птолемея:**")
        st.latex(r"d\cdot d=a\cdot a+b\cdot b")
        st.latex(r"d^2=a^2+b^2")
        st.latex(r"d=\sqrt{a^2+b^2}")
        st.success("Получили теорему Пифагора.")
        st.write(f"Проверка: {d*d:.8f} = {a*a+b*b:.8f}")

    with right:
        points = [(0, 0), (a, 0), (a, b), (0, b)]
        fig = base_figure("Прямоугольник и диагонали")
        add_polygon(fig, points, [0, 1, 2, 3])
        add_diagonals(fig, points, [0, 1, 2, 3])
        add_points(fig, points)
        fig.add_annotation(x=a/2, y=-0.1*b, text=f"a = {a:.1f}", showarrow=False)
        fig.add_annotation(x=a+0.1*a, y=b/2, text=f"b = {b:.1f}", showarrow=False)
        fig.add_annotation(x=a/2+0.1, y=b/2+0.1, text=f"d = {d:.3f}", showarrow=False)
        show_plot(fig, "fig_pythagoras")


# ============================================================
# 7. РАЗДЕЛ 5. ГЕОМЕТРИЧЕСКИЕ ВЫВОДЫ ТРИГОНОМЕТРИЧЕСКИХ ФОРМУЛ
# ============================================================

def trig_points(alpha_deg, beta_deg, mode):
    """Координаты A,B,C,D на окружности диаметра BD=1.

    B=(0,0), D=(1,0); центр окружности (1/2,0), радиус 1/2.
    Точка верхней полуокружности для угла θ:
        (cos²θ, sinθ cosθ).
    Для нижней полуокружности меняется знак y.

    mode='sum': A и C по разные стороны диаметра, порядок A-B-C-D.
    mode='difference': A и C по одну сторону, alpha > beta,
                       порядок B-A-C-D.
    """
    alpha, beta = math.radians(alpha_deg), math.radians(beta_deg)
    B, D = (0.0, 0.0), (1.0, 0.0)
    A = (math.cos(alpha)**2, math.sin(alpha)*math.cos(alpha))
    if mode == "sum":
        C = (math.cos(beta)**2, -math.sin(beta)*math.cos(beta))
    else:
        C = (math.cos(beta)**2, math.sin(beta)*math.cos(beta))
    return {"A": A, "B": B, "C": C, "D": D}


def trig_figure(points, mode):
    """Рисует единичный по диаметру круг, четырёхугольник и нужные диагонали."""
    fig = base_figure("Окружность диаметра BD = 1", height=540)
    add_circle(fig, (0.5, 0), 0.5, "Окружность диаметра 1")
    names = list("ABCD")
    coords = [points[n] for n in names]

    if mode == "sum":
        order = [0, 1, 2, 3]  # A-B-C-D
        diagonals = [("A", "C"), ("B", "D")]
        note = "A и C лежат по разные стороны диаметра BD"
    else:
        order = [1, 0, 2, 3]  # B-A-C-D
        diagonals = [("B", "C"), ("A", "D")]
        note = "A и C лежат по одну сторону диаметра; α > β"

    add_polygon(fig, coords, order, "Стороны", "#1769AA", 3)
    for first, second in diagonals:
        fig.add_trace(go.Scatter(
            x=[points[first][0], points[second][0]],
            y=[points[first][1], points[second][1]],
            mode="lines", name=f"Диагональ {first}{second}",
            line=dict(color="#E38B25", width=2, dash="dash"),
        ))

    # Хорда AC выделена: именно её длина связывается с sin(alpha±beta).
    fig.add_trace(go.Scatter(
        x=[points["A"][0], points["C"][0]],
        y=[points["A"][1], points["C"][1]],
        mode="lines", name="Хорда AC",
        line=dict(color="#2E8B57", width=4),
    ))
    add_points(fig, coords, names, ["#1769AA", "#C62828", "#1769AA", "#C62828"])
    fig.add_trace(go.Scatter(
        x=[0, 1], y=[0, 0], mode="lines", name="Диаметр BD=1",
        line=dict(color="#333333", width=3),
    ))
    fig.add_annotation(
        x=0.02, y=0.98, xref="paper", yref="paper",
        text=note, showarrow=False, xanchor="left",
    )
    fig.update_xaxes(range=[-0.1, 1.1])
    fig.update_yaxes(range=[-0.68, 0.68], scaleanchor="x", scaleratio=1)
    return fig


def trig_steps(mode, alpha, beta, lengths):
    """Текст четырёх этапов доказательства выбранной формулы."""
    if mode == "sum":
        return [
            ("1. Построение", 
             "BD — диаметр, BD=1. Точки A и C лежат по разные стороны диаметра. "
             "По теореме Фалеса углы BAD и BCD прямые."),
            ("2. Стороны прямоугольных треугольников",
             f"В треугольнике ABD: AB=cos α={lengths['AB']:.6f}, "
             f"AD=sin α={lengths['AD']:.6f}.\n\n"
             f"В треугольнике CBD: BC=cos β={lengths['BC']:.6f}, "
             f"CD=sin β={lengths['CD']:.6f}."),
            ("3. Хорда AC",
             f"Угол ABC равен α+β={alpha+beta:.0f}°. Хорда AC стягивает этот "
             "вписанный угол. В окружности диаметра 1 длина хорды, "
             "соответствующей вписанному углу θ, равна sin θ.\n\n"
             f"Следовательно, AC=sin(α+β)={lengths['AC']:.6f}."),
            ("4. Теорема Птолемея",
             "Для A-B-C-D: AC·BD=AB·CD+BC·DA. Так как BD=1, "
             "получаем AC=cos α·sin β+cos β·sin α. "
             "Подставляя AC=sin(α+β), получаем формулу синуса суммы."),
        ]

    return [
        ("1. Построение и условие на углы",
         f"BD — диаметр, BD=1. Точки A и C находятся ПО ОДНУ СТОРОНУ диаметра. "
         f"Выбраны углы 0<β<α<90°: α={alpha:.0f}°, β={beta:.0f}°. "
         "Порядок вершин вписанного четырёхугольника: B-A-C-D."),
        ("2. Стороны прямоугольных треугольников",
         "По теореме Фалеса треугольники ABD и CBD прямоугольные.\n\n"
         f"AB=cos α={lengths['AB']:.6f}, AD=sin α={lengths['AD']:.6f},\n"
         f"BC=cos β={lengths['BC']:.6f}, CD=sin β={lengths['CD']:.6f}."),
        ("3. Почему AC=sin(α−β)",
         f"∠ADB=90°−α={90-alpha:.0f}°, ∠CDB=90°−β={90-beta:.0f}°.\n\n"
         "Так как лучи DA и DC находятся внутри прямого угла BDA, угол ADC "
         "равен разности этих углов: ∠ADC=(90°−β)−(90°−α)=α−β.\n\n"
         "Хорда AC стягивает вписанный угол α−β. При диаметре 1: "
         f"AC=sin(α−β)={lengths['AC']:.6f}."),
        ("4. Теорема Птолемея",
         "Для четырёхугольника B-A-C-D: BA·CD+AC·BD=BC·AD. "
         "Подставляя BD=1 и длины сторон, получаем: "
         "cos α·sin β+AC=cos β·sin α. Отсюда "
         "AC=sin α·cos β−cos α·sin β. Но AC=sin(α−β), "
         "следовательно, получаем формулу синуса разности."),
    ]


def tab_trigonometry():
    """Интерактивные геометрические доказательства синуса суммы и разности."""
    st.subheader("Геометрические следствия: синус суммы и синус разности")
    st.write(
        "Окружность имеет диаметр 1. Меняйте углы и наблюдайте, "
        "как хорды прямоугольных треугольников участвуют в теореме Птолемея."
    )

    mode_title = st.radio(
        "Выберите формулу", ["Синус суммы", "Синус разности"],
        horizontal=True, key="trig_mode",
    )
    mode = "sum" if mode_title == "Синус суммы" else "difference"

    c1, c2 = st.columns(2)
    with c1:
        alpha = st.slider("Угол α (градусы)", 10, 85, 40, 1, key="trig_alpha")
    if mode == "sum":
        with c2:
            beta = st.slider("Угол β (градусы)", 5, 85, 25, 1, key="trig_beta_sum")
        st.caption("A и C по разные стороны диаметра; ∠ABC = α + β.")
    else:
        # Ограничиваем сохранённое значение β, если пользователь уменьшил α.
        max_beta = int(alpha) - 1
        if st.session_state.get("trig_beta_diff", 25) > max_beta:
            st.session_state.trig_beta_diff = max_beta
        with c2:
            beta = st.slider(
                "Угол β (обязательно β < α)", 1, max_beta,
                min(25, max_beta), 1, key="trig_beta_diff",
            )
        st.caption("A и C находятся по одну сторону диаметра, причём 0 < β < α < 90°.")

    points = trig_points(alpha, beta, mode)
    AB = distance(points["A"], points["B"])
    AD = distance(points["A"], points["D"])
    BC = distance(points["B"], points["C"])
    CD = distance(points["C"], points["D"])
    AC = distance(points["A"], points["C"])
    BD = distance(points["B"], points["D"])
    lengths = {"AB": AB, "AD": AD, "BC": BC, "CD": CD, "AC": AC, "BD": BD}

    if mode == "sum":
        # Диагонали A-B-C-D — AC и BD; противоположные стороны AB/CD и BC/DA.
        ptolemy_left = AC * BD
        ptolemy_right = AB * CD + BC * AD
        formula_left = math.sin(math.radians(alpha + beta))
        formula_right = (math.sin(math.radians(alpha))*math.cos(math.radians(beta))
                         + math.cos(math.radians(alpha))*math.sin(math.radians(beta)))
        final_formula = r"\sin(\alpha+\beta)=\sin\alpha\cos\beta+\cos\alpha\sin\beta"
        ptolemy_formula = r"AC\cdot BD=AB\cdot CD+BC\cdot DA"
    else:
        # Для порядка B-A-C-D диагонали — BC и AD.
        ptolemy_left = BC * AD
        ptolemy_right = AB * CD + AC * BD
        formula_left = math.sin(math.radians(alpha - beta))
        formula_right = (math.sin(math.radians(alpha))*math.cos(math.radians(beta))
                         - math.cos(math.radians(alpha))*math.sin(math.radians(beta)))
        final_formula = r"\sin(\alpha-\beta)=\sin\alpha\cos\beta-\cos\alpha\sin\beta"
        ptolemy_formula = r"BA\cdot CD+AC\cdot BD=BC\cdot AD"

    drawing, proof = st.columns([1.15, 1])
    with drawing:
        show_plot(trig_figure(points, mode), "fig_trigonometry")
    with proof:
        st.markdown("**Вычисленные хорды:**")
        for name, value in lengths.items():
            st.write(f"{name} = {value:.7f}")
        st.markdown("**Теорема Птолемея:**")
        st.latex(ptolemy_formula)
        st.write(f"Левая часть = {ptolemy_left:.10f}")
        st.write(f"Правая часть = {ptolemy_right:.10f}")
        st.write(f"Разность частей = {abs(ptolemy_left-ptolemy_right):.3e}")
        st.markdown("**Полученная формула:**")
        st.latex(final_formula)
        st.write(f"Проверка численно: {formula_left:.10f} = {formula_right:.10f}")

    st.divider()
    steps = trig_steps(mode, alpha, beta, lengths)
    step_names = [s[0] for s in steps]
    selected = st.selectbox(
        "Пошаговое доказательство",
        options=range(len(steps)),
        format_func=lambda i: step_names[i],
        key="trig_step",
    )
    st.markdown(f"**{steps[selected][0]}**")
    st.write(steps[selected][1])
    with st.expander("Показать доказательство целиком"):
        for title, explanation in steps:
            st.markdown(f"**{title}**")
            st.write(explanation)

    if abs(ptolemy_left-ptolemy_right) < 1e-9 and abs(formula_left-formula_right) < 1e-9:
        st.success("Численная проверка согласуется с геометрическим доказательством.")


# ============================================================
# ДОПОЛНИТЕЛЬНЫЕ ФУНКЦИИ ДЛЯ ВИЗУАЛЬНОГО ДОКАЗАТЕЛЬСТВА
# ============================================================

def visual_midpoint(point_a, point_b):
    """Координаты середины отрезка — используем для размещения подписей."""
    return ((point_a[0] + point_b[0]) / 2.0, (point_a[1] + point_b[1]) / 2.0)


def visual_random_cyclic_quad():
    """Создаёт выпуклый четырёхугольник P-Q-R-S на одной окружности.

    Минимальный промежуток между соседними углами не даёт случайно
    получить почти совпавшие вершины и слишком узкие треугольники.
    """
    radius = random.uniform(3.5, 5.5)
    cx, cy = random.uniform(-0.5, 0.5), random.uniform(-0.5, 0.5)
    for _ in range(500):
        angles = sorted(random.sample(range(360), 4))
        gaps = [
            angles[i + 1] - angles[i] for i in range(3)
        ] + [360 - angles[-1] + angles[0]]
        if min(gaps) >= 20:
            break
    return [
        (cx + radius * math.cos(math.radians(t)),
         cy + radius * math.sin(math.radians(t)))
        for t in angles
    ]


def visual_random_noncyclic_quad():
    """Создаёт выпуклый невписанный четырёхугольник с заметным Δ > 0.

    Берём четыре луча, направленные под углами 90 градусов друг к другу,
    и выбираем для вершин разные радиусы. Такой порядок даёт выпуклый
    четырёхугольник, а неодинаковые радиусы обычно нарушают цикличность.
    Дополнительно проверяем выпуклость и требуем заметное строгое неравенство.
    Это также не позволяет окружности через первые три точки становиться
    чрезмерно большой и теряться за границами исходного рисунка.
    """
    for _ in range(3000):
        rotation = random.uniform(0, 2 * math.pi)
        radii = [random.uniform(2.0, 6.0) for _ in range(4)]
        points = [
            (radii[i] * math.cos(rotation + i * math.pi / 2),
             radii[i] * math.sin(rotation + i * math.pi / 2))
            for i in range(4)
        ]
        hull = convex_hull_indices(points)
        if len(hull) != 4:
            continue
        ordered = [points[index] for index in hull]
        data = ptolemy_data(ordered)
        if data["delta"] > 1e-3 * max(1.0, data["right"]):
            circle = circumcircle_three(*ordered[:3])
            if circle is not None:
                center, radius = circle
                width = max(
                    max(p[0] for p in ordered) - min(p[0] for p in ordered),
                    max(p[1] for p in ordered) - min(p[1] for p in ordered),
                )
                if radius < 3 * width:
                    return ordered

    # Резервный контрольный пример, заведомо выпуклый и невписанный.
    return [(0.0, 0.0), (4.0, 0.0), (5.0, 2.0), (0.0, 3.0)]


def visual_angle_between(u, v):
    """Возвращает меньший угол между ненулевыми векторами в радианах."""
    dot = u[0] * v[0] + u[1] * v[1]
    product = math.hypot(*u) * math.hypot(*v)
    if product == 0:
        return 0.0
    cosine = max(-1.0, min(1.0, dot / product))
    return math.acos(cosine)


def visual_pack_triangles(triangles, display_scale=1.0, gap=1.2):
    """Расставляет треугольники рядом, сохраняя их форму и заданный масштаб."""
    packed = []
    cursor = 0.0
    for triangle in triangles:
        scaled = [(x * display_scale, y * display_scale) for x, y in triangle]
        min_x = min(p[0] for p in scaled)
        max_x = max(p[0] for p in scaled)
        min_y = min(p[1] for p in scaled)
        moved = [(x + cursor - min_x, y - min_y) for x, y in scaled]
        packed.append(moved)
        cursor += (max_x - min_x) + gap
    return packed


def visual_circumcircle(points):
    """Окружность, проходящая через первые три точки, если она существует."""
    return circumcircle_three(points[0], points[1], points[2])


def visual_proof_geometry(points):
    """Готовит координаты и длины для трёх масштабированных треугольников.

    Исходный выпуклый четырёхугольник имеет вершины P-Q-R-S по порядку.
    Обозначения пользователя:
        a = PQ, b = QR, A = RS, B = SP;
        c = QS, C = PR.

    Берём три треугольника:
        a·ΔQRS: стороны ab, aA, ac;
        b·ΔPQS: стороны ab, bB, bc;
        c·ΔPQR: стороны ac, bc, cC.

    После совмещения равных пар ab=ba, ac=ca, bc=cb
    остаются стороны aA, bB, cC. В программе они подписываются Aa, Bb, Cc.
    """
    P, Q, R, S = points
    a, b, A, B = distance(P, Q), distance(Q, R), distance(R, S), distance(S, P)
    c, C = distance(Q, S), distance(P, R)

    # Диагональ QS делит угол PQR на два угла:
    # theta1 = угол RQS, theta2 = угол SQP.
    qr = (R[0] - Q[0], R[1] - Q[1])
    qs = (S[0] - Q[0], S[1] - Q[1])
    qp = (P[0] - Q[0], P[1] - Q[1])
    theta1 = visual_angle_between(qr, qs)
    theta2 = visual_angle_between(qs, qp)
    theta = theta1 + theta2

    # Первый исходный треугольник ΔQRS: QR=b, QS=c, угол между ними theta1.
    raw1 = [(0.0, 0.0), (b, 0.0), (c * math.cos(theta1), c * math.sin(theta1))]

    # Второй исходный треугольник ΔPQS: QP=a, QS=c, угол theta2.
    # Для раздельного рисунка кладём QS ниже основания QP.
    raw2 = [(0.0, 0.0), (a, 0.0), (c * math.cos(theta2), -c * math.sin(theta2))]

    # Третий исходный треугольник ΔPQR: QP=a, QR=b, угол theta между ними.
    raw3 = [(0.0, 0.0), (a, 0.0), (b * math.cos(theta), b * math.sin(theta))]

    # Масштабируем треугольники соответственно в a, b и c раз.
    # Теперь стороны имеют требуемые произведения длин.
    scaled1 = [(x * a, y * a) for x, y in raw1]
    scaled2 = [(x * b, y * b) for x, y in raw2]
    scaled3 = [(x * c, y * c) for x, y in raw3]

    # Нормируем размеры рисунков, не изменяя взаимные отношения сторон.
    max_original = max(a, b, A, B, c, C)
    raw_display_scale = 5.0 / max_original if max_original else 1.0
    max_product = max(a * b, a * c, a * A, b * c, b * B, c * C)
    product_display_scale = 5.0 / max_product if max_product else 1.0

    separate_raw = visual_pack_triangles(
        [raw1, raw2, raw3], raw_display_scale, gap=1.5
    )
    separate_scaled = visual_pack_triangles(
        [scaled1, scaled2, scaled3], product_display_scale, gap=1.5
    )

    # Сборочная конфигурация.
    # O — общий конец равных оснований ba=ab=ab.
    # X — второй конец общего основания; его длина OX=ab.
    # U лежит на луче ca, V — на луче cb.
    O = (0.0, 0.0)
    X = (a * b, 0.0)
    U = (a * c * math.cos(theta1), a * c * math.sin(theta1))
    V = (b * c * math.cos(theta2), -b * c * math.sin(theta2))

    # Первый и второй треугольники имеют общее основание OX.
    assembled1 = [O, X, U]   # a·ΔQRS
    assembled2 = [O, X, V]   # b·ΔPQS

    # Третий треугольник поворачиваем и переносим в угол UOV.
    # Его стороны OU=ac и OV=bc совпадают с ca и cb.
    assembled3 = [O, U, V]   # c·ΔPQR

    # Все координаты сборочных треугольников переводим в единый экранный масштаб.
    assembled_display = [
        [(x * product_display_scale, y * product_display_scale) for x, y in triangle]
        for triangle in (assembled1, assembled2, assembled3)
    ]

    # Остаточные отрезки после наложения равных частей:
    # XU = aA, XV = bB, UV = cC.
    residual = {"X": X, "U": U, "V": V}
    residual_display = {
        name: (point[0] * product_display_scale, point[1] * product_display_scale)
        for name, point in residual.items()
    }
    residual_lengths = {
        "Aa": distance(X, U),
        "Bb": distance(X, V),
        "Cc": distance(U, V),
    }
    products = {"Aa": a * A, "Bb": b * B, "Cc": c * C}

    # Теорема Птолемея в пользовательских обозначениях: aA+bB=cC.
    delta = a * A + b * B - c * C
    tolerance = 1e-9 * max(1.0, a * A, b * B, c * C)
    is_cyclic = abs(delta) <= tolerance

    # Площадь треугольника XUV: ноль для вписанного четырёхугольника,
    # положительна для невписанного выпуклого четырёхугольника.
    area = abs(cross_product(X, U, V)) / 2.0

    circle = visual_circumcircle(points)
    circle_display = None
    if circle:
        center, radius = circle
        cx = sum(p[0] for p in points) / 4.0
        cy = sum(p[1] for p in points) / 4.0
        span = max(
            max(p[0] for p in points) - min(p[0] for p in points),
            max(p[1] for p in points) - min(p[1] for p in points),
            1.0,
        )
        scale = 7.0 / span
        circle_display = [
            ((center[0] + radius * math.cos(2 * math.pi * i / 180) - cx) * scale,
             (center[1] + radius * math.sin(2 * math.pi * i / 180) - cy) * scale)
            for i in range(181)
        ]

    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    center_x = sum(xs) / 4.0
    center_y = sum(ys) / 4.0
    original_span = max(max(xs) - min(xs), max(ys) - min(ys), 1.0)
    original_scale = 7.0 / original_span
    original_display = [
        ((x - center_x) * original_scale, (y - center_y) * original_scale)
        for x, y in points
    ]

    # Третий треугольник в кадре «ещё отдельно» ставим справа от первых двух.
    t3_detached = separate_scaled[2]
    first_two = [assembled1, assembled2]
    first_two_points = [p for tri in first_two for p in tri]
    max_x = max(p[0] for p in first_two_points) * product_display_scale
    detached_scaled = [(x, y) for x, y in t3_detached]
    min_x = min(p[0] for p in detached_scaled)
    shift = max_x + 2.0 - min_x
    detached_scaled = [(x + shift, y) for x, y in detached_scaled]

    # Вычисления углов нужны для текстового пояснения совмещения.
    return {
        "points": points,
        "lengths": {"a": a, "b": b, "A": A, "B": B, "c": c, "C": C},
        "angles": {"theta1": theta1, "theta2": theta2, "theta": theta},
        "raw_separate": separate_raw,
        "scaled_separate": separate_scaled,
        "assembled": [assembled1, assembled2, assembled3],
        "assembled_display": assembled_display,
        "detached_third": detached_scaled,
        "residual": residual,
        "residual_display": residual_display,
        "residual_lengths": residual_lengths,
        "products": products,
        "delta": delta,
        "tolerance": tolerance,
        "is_cyclic": is_cyclic,
        "area": area,
        "product_scale": product_display_scale,
        "original_display": original_display,
        "circle_display": circle_display,
    }


def visual_empty_trace(
    name="", color="#333333", width=2, mode="lines", dash="solid", point_count=4
):
    """Создаёт пустой Plotly-слой заданной длины.

    В анимации число координат каждого слоя должно оставаться постоянным:
    это помогает Plotly корректно перемещать точки между соседними кадрами.
    """
    return go.Scatter(
        x=[None] * point_count,
        y=[None] * point_count,
        mode=mode,
        name=name,
        line=dict(color=color, width=width, dash=dash),
        hoverinfo="skip",
        showlegend=False,
    )


def visual_polygon_trace(triangle, name, color, fill_alpha=0.13):
    """Треугольник с полупрозрачной заливкой; замыкаем линию четвёртой точкой."""
    if triangle is None:
        return visual_empty_trace(name=name, color=color)
    closed = [triangle[0], triangle[1], triangle[2], triangle[0]]
    rgb = tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))
    return go.Scatter(
        x=[p[0] for p in closed],
        y=[p[1] for p in closed],
        mode="lines",
        name=name,
        fill="toself",
        fillcolor=f"rgba({rgb[0]},{rgb[1]},{rgb[2]},{fill_alpha})",
        line=dict(color=color, width=2),
        hoverinfo="skip",
        showlegend=False,
    )


def visual_segments_trace(segments, name, color, width=5, dash="solid"):
    """Отрисовывает несколько отрезков одним цветом с разделителями None."""
    xs, ys = [], []
    for first, second in segments:
        xs.extend([first[0], second[0], None])
        ys.extend([first[1], second[1], None])
    # В каждом кадре линии имеют одинаковое число координат (6).
    # Если показан один отрезок, оставшиеся три позиции заполняются None.
    while len(xs) < 6:
        xs.append(None)
        ys.append(None)
    if not xs:
        return visual_empty_trace(name, color, width, point_count=6)
    return go.Scatter(
        x=xs[:6], y=ys[:6], mode="lines", name=name,
        line=dict(color=color, width=width, dash=dash),
        hovertemplate=f"<b>{name}</b><extra></extra>",
        showlegend=False,
    )


def visual_labels_trace(items, name="Обозначения", size=13):
    """Оставляет слой подписей пустым, чтобы текст не закрывал геометрию.

    В предыдущем варианте крупные подписи с белыми прямоугольными плашками
    располагались непосредственно на сторонах треугольников. Когда несколько
    сторон сходились в одной точке или совпадали после совмещения, плашки
    перекрывали друг друга и закрывали важные участки линий.

    Поэтому в новой версии подписи длин сторон вынесены из области чертежа
    в отдельную цветовую легенду под анимацией. Сами совпадающие отрезки
    остаются хорошо видимыми, а их названия доступны при наведении мыши.

    Эта функция сохраняет пустой текстовый слой фиксированного размера,
    поскольку анимация Plotly использует одинаковое число слоёв в каждом кадре.
    """
    count = 12
    return go.Scatter(
        x=[None] * count,
        y=[None] * count,
        text=[""] * count,
        mode="text",
        textfont=dict(size=13, family="Arial"),
        hoverinfo="skip",
        showlegend=False,
    )


def visual_point_labels_trace(points, names):
    """Буквенные подписи исходных вершин или сборочных точек."""
    coords = list(points)
    labels = list(names)
    while len(coords) < 4:
        coords.append((None, None))
        labels.append("")
    return go.Scatter(
        x=[p[0] for p in coords[:4]],
        y=[p[1] for p in coords[:4]],
        text=labels[:4],
        mode="markers+text",
        textposition="top center",
        marker=dict(size=7, color="#1769AA", opacity=0.0),
        textfont=dict(size=13, color="#174A75", family="Arial"),
        showlegend=False,
        hoverinfo="skip",
    )


def visual_triangle_labels(triangle, labels, colors=None):
    """Координаты подписей у трёх сторон треугольника."""
    if colors is None:
        colors = ["#333333"] * 3
    # Порядок сторон: 0-1, 0-2, 1-2.
    pairs = [(0, 1), (0, 2), (1, 2)]
    items = []
    for label, color, (i, j) in zip(labels, colors, pairs):
        p, q = triangle[i], triangle[j]
        items.append(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, label, color))
    return items


def visual_animation_frame(geometry, stage):
    """Формирует фиксированный набор Plotly-слоёв для указанного этапа."""
    blue = "#2563EB"    # цвет пары ba=ab
    green = "#159447"   # цвет пары ca=ac
    orange = "#E28A18"  # цвет пары cb=bc
    red = "#C62828"     # остаток Aa
    purple = "#8E44AD"  # остаток Bb
    gold = "#B7791F"    # остаток Cc

    empty = [
        visual_empty_trace("a·ΔQRS", "#2878B5", point_count=4),
        visual_empty_trace("b·ΔPQS", "#2A9D65", point_count=4),
        visual_empty_trace("c·ΔPQR", "#D78B28", point_count=4),
        visual_empty_trace("ba = ab", blue, 6, point_count=6),
        visual_empty_trace("ca = ac", green, 6, point_count=6),
        visual_empty_trace("cb = bc", orange, 6, point_count=6),
        visual_empty_trace("Aa", red, 6, point_count=6),
        visual_empty_trace("Bb", purple, 6, point_count=6),
        visual_empty_trace("Cc", gold, 6, point_count=6),
        visual_empty_trace("Остаточная фигура", "#444444", 2, point_count=4),
        visual_empty_trace("Исходный четырёхугольник", "#333333", 3, point_count=5),
        visual_empty_trace("Окружность", "#8A55B2", 2, point_count=181),
        visual_empty_trace("Диагонали", "#D97706", 2, dash="dash", point_count=6),
        visual_point_labels_trace([], []),
        visual_labels_trace([]),
    ]

    P, Q, R, S = geometry["points"]
    lengths = geometry["lengths"]
    a, b, A, B, c, C = (
        lengths["a"], lengths["b"], lengths["A"],
        lengths["B"], lengths["c"], lengths["C"],
    )
    t1s, t2s, t3s = geometry["scaled_separate"]
    t1a, t2a, t3a = geometry["assembled"]

    # --------------------------------------------------------
    # ЭТАП 1. Исходный четырёхугольник и его шесть длин.
    # --------------------------------------------------------
    if stage == 0:
        orig = geometry["original_display"]
        closed = orig + [orig[0]]
        empty[10] = go.Scatter(
            x=[p[0] for p in closed], y=[p[1] for p in closed],
            mode="lines", line=dict(color="#333333", width=3),
            name="Исходный четырёхугольник", showlegend=False,
        )
        if geometry["circle_display"]:
            circle = geometry["circle_display"]
            empty[11] = go.Scatter(
                x=[p[0] for p in circle], y=[p[1] for p in circle],
                mode="lines", line=dict(color="#8A55B2", width=2, dash="dash"),
                name="Окружность через P,Q,R", showlegend=False,
            )
        # Диагонали QS=c и PR=C.
        empty[12] = visual_segments_trace(
            [(orig[1], orig[3]), (orig[0], orig[2])],
            "Диагонали c и C", "#D97706", 2, "dash"
        )
        empty[13] = visual_point_labels_trace(orig, ["P", "Q", "R", "S"])
        label_items = [
            (*visual_midpoint(orig[0], orig[1]), f"a={a:.2f}", "#1769AA"),
            (*visual_midpoint(orig[1], orig[2]), f"b={b:.2f}", "#1769AA"),
            (*visual_midpoint(orig[2], orig[3]), f"A={A:.2f}", "#1769AA"),
            (*visual_midpoint(orig[3], orig[0]), f"B={B:.2f}", "#1769AA"),
            (*visual_midpoint(orig[1], orig[3]), f"c={c:.2f}", "#D97706"),
            (*visual_midpoint(orig[0], orig[2]), f"C={C:.2f}", "#D97706"),
        ]
        empty[14] = visual_labels_trace(label_items)

    # --------------------------------------------------------
    # ЭТАПЫ 2 и 3. Три исходных треугольника отдельно и масштабирование.
    # --------------------------------------------------------
    elif stage in (1, 2, 3):
        if stage == 1:
            tris = geometry["raw_separate"]
            edge_labels = [
                ["b", "c", "A"],
                ["a", "c", "B"],
                ["a", "b", "C"],
            ]
        else:
            tris = geometry["scaled_separate"]
            edge_labels = [
                ["ba", "ca", "Aa"],
                ["ab", "cb", "Bb"],
                ["ac", "bc", "Cc"],
            ]

        empty[0] = visual_polygon_trace(tris[0], "a·ΔQRS", "#2878B5")
        empty[1] = visual_polygon_trace(tris[1], "b·ΔPQS", "#2A9D65")
        empty[2] = visual_polygon_trace(tris[2], "c·ΔPQR", "#D78B28")

        label_items = []
        if stage == 3:
            # Цвет подписи каждой стороны согласован с цветом её равной пары.
            edge_colors = [
                [blue, green, "#C62828"],
                [blue, orange, "#8E44AD"],
                [green, orange, "#B7791F"],
            ]
        else:
            edge_colors = [["#333333"] * 3] * 3

        for tri, labels, colors in zip(tris, edge_labels, edge_colors):
            label_items.extend(visual_triangle_labels(tri, labels, colors))
        empty[14] = visual_labels_trace(label_items, size=12)

        if stage == 3:
            # Выделяем одинаковые произведения одинаковыми цветами.
            # Стороны в каждом треугольнике идут в порядке 0-1, 0-2, 1-2.
            first, second, third = tris
            empty[3] = visual_segments_trace(
                [(first[0], first[1]), (second[0], second[1])],
                "ba = ab", blue, 6
            )
            empty[4] = visual_segments_trace(
                [(first[0], first[2]), (third[0], third[1])],
                "ca = ac", green, 6
            )
            empty[5] = visual_segments_trace(
                [(second[0], second[2]), (third[0], third[2])],
                "cb = bc", orange, 6
            )

    # --------------------------------------------------------
    # ЭТАП 4. Совмещаем первый и второй треугольники по ba=ab.
    # Третий пока расположен отдельно.
    # --------------------------------------------------------
    elif stage == 4:
        first, second = geometry["assembled_display"][:2]
        third = geometry["detached_third"]
        empty[0] = visual_polygon_trace(first, "a·ΔQRS", "#2878B5", 0.10)
        empty[1] = visual_polygon_trace(second, "b·ΔPQS", "#2A9D65", 0.10)
        empty[2] = visual_polygon_trace(third, "c·ΔPQR — отдельно", "#D78B28", 0.10)
        empty[3] = visual_segments_trace([(first[0], first[1])], "ba = ab", blue, 7)
        empty[4] = visual_segments_trace(
            [(first[0], first[2]), (third[0], third[1])], "ca и ac", green, 6
        )
        empty[5] = visual_segments_trace(
            [(second[0], second[2]), (third[0], third[2])], "cb и bc", orange, 6
        )
        label_items = [
            (*visual_midpoint(first[0], first[1]), "ba = ab", blue),
            (*visual_midpoint(first[0], first[2]), "ca", green),
            (*visual_midpoint(second[0], second[2]), "cb", orange),
            (*visual_midpoint(first[1], first[2]), "Aa", red),
            (*visual_midpoint(second[1], second[2]), "Bb", purple),
            (*visual_midpoint(third[0], third[1]), "ac", green),
            (*visual_midpoint(third[0], third[2]), "bc", orange),
            (*visual_midpoint(third[1], third[2]), "Cc", gold),
        ]
        empty[13] = visual_point_labels_trace(
            [first[0], first[1], first[2], second[2]], ["O", "X", "U", "V"]
        )
        empty[14] = visual_labels_trace(label_items)

    # --------------------------------------------------------
    # ЭТАП 5. Совмещаем третий треугольник с углом между ca и cb.
    # --------------------------------------------------------
    elif stage == 5:
        first, second, third = geometry["assembled_display"]
        empty[0] = visual_polygon_trace(first, "a·ΔQRS", "#2878B5", 0.08)
        empty[1] = visual_polygon_trace(second, "b·ΔPQS", "#2A9D65", 0.08)
        empty[2] = visual_polygon_trace(third, "c·ΔPQR", "#D78B28", 0.08)
        empty[3] = visual_segments_trace(
            [(first[0], first[1]), (second[0], second[1])], "ba = ab", blue, 7
        )
        empty[4] = visual_segments_trace(
            [(first[0], first[2]), (third[0], third[1])], "ca = ac", green, 7
        )
        empty[5] = visual_segments_trace(
            [(second[0], second[2]), (third[0], third[2])], "cb = bc", orange, 7
        )
        theta1 = geometry["angles"]["theta1"]
        theta2 = geometry["angles"]["theta2"]
        angle_radius = 0.32 * min(a * c, b * c) * geometry["product_scale"]
        angle_middle = (theta1 - theta2) / 2.0
        angle_label_point = (
            angle_radius * math.cos(angle_middle),
            angle_radius * math.sin(angle_middle),
        )
        label_items = [
            (*visual_midpoint(first[0], first[1]), "ba = ab", blue),
            (*visual_midpoint(first[0], first[2]), "ca = ac", green),
            (*visual_midpoint(second[0], second[2]), "cb = bc", orange),
            (*visual_midpoint(first[1], first[2]), "Aa", red),
            (*visual_midpoint(second[1], second[2]), "Bb", purple),
            (*visual_midpoint(third[1], third[2]), "Cc", gold),
            (*angle_label_point, "θ₁ + θ₂", "#333333"),
        ]
        empty[13] = visual_point_labels_trace(
            [first[0], first[1], first[2], second[2]], ["O", "X", "U", "V"]
        )
        empty[14] = visual_labels_trace(label_items)

    # --------------------------------------------------------
    # ЭТАП 7. Показываем остаточную фигуру X-U-V в исходной сборке.
    #
    # Для вписанного четырёхугольника X, U, V лежат на одной прямой.
    # Для невписанного четырёхугольника они образуют обычный треугольник.
    # --------------------------------------------------------
    elif stage == 6:
        residual = geometry["residual_display"]
        X, U, V = residual["X"], residual["U"], residual["V"]

        if not geometry["is_cyclic"]:
            # Полупрозрачная заливка подчёркивает невырожденный остаточный треугольник.
            empty[9] = visual_polygon_trace(
                [X, U, V], "Остаточный треугольник", "#D94B4B", 0.16
            )
            # Три стороны треугольника имеют длины Aa, Bb и Cc.
            empty[6] = visual_segments_trace([(X, U)], "Aa", red, 7)
            empty[7] = visual_segments_trace([(X, V)], "Bb", purple, 7)
            empty[8] = visual_segments_trace([(U, V)], "Cc", gold, 7)
        else:
            # Вписанный случай: X, U, V коллинеарны.
            # Показываем общий отрезок Cc тонкой пунктирной линией,
            # а части Aa и Bb — более толстыми цветными линиями поверх него.
            empty[8] = visual_segments_trace(
                [(U, V)], "Cc = Aa + Bb", gold, 3, "dash"
            )
            empty[6] = visual_segments_trace([(X, U)], "Aa", red, 7)
            empty[7] = visual_segments_trace([(X, V)], "Bb", purple, 7)

        # Подписи точек помогают увидеть геометрическую сборку.
        empty[13] = visual_point_labels_trace([X, U, V], ["X", "U", "V"])
        empty[14] = visual_labels_trace([])

    # --------------------------------------------------------
    # ЭТАП 8. Разносим отрезки для прямого сравнения длин.
    #
    # Верхняя горизонтальная строка:
    #       Aa затем Bb (два отрезка стоят вплотную друг к другу).
    #
    # Нижняя горизонтальная строка:
    #       Cc начинается на той же вертикали, что и верхняя строка.
    #
    # Перенос и поворот отрезков не меняют их длины.
    # Для вписанного случая правые концы совпадают.
    # Для невписанного сумма Aa+Bb длиннее Cc.
    # --------------------------------------------------------
    elif stage == 7:
        products = geometry["products"]

        # Масштаб выбираем так, чтобы верхняя сумма занимала около 7 условных единиц.
        # Один и тот же масштаб применяется ко всем трём отрезкам.
        total_upper = products["Aa"] + products["Bb"]
        lower_length = products["Cc"]
        maximum_length = max(total_upper, lower_length, 1e-12)
        comparison_scale = 7.0 / maximum_length

        length_Aa = products["Aa"] * comparison_scale
        length_Bb = products["Bb"] * comparison_scale
        length_Cc = products["Cc"] * comparison_scale

        # Обе строки начинаются в точках с x=0.
        # Aa и Bb расположены сверху, Cc — снизу.
        start_x = 0.0
        upper_y = 1.45
        lower_y = -1.45

        # Стык Aa и Bb — конец первого и начало второго отрезка.
        split_x = start_x + length_Aa
        upper_end_x = split_x + length_Bb
        lower_end_x = start_x + length_Cc

        # Координаты концов трёх горизонтальных отрезков.
        top_start = (start_x, upper_y)
        top_split = (split_x, upper_y)
        top_end = (upper_end_x, upper_y)
        bottom_start = (start_x, lower_y)
        bottom_end = (lower_end_x, lower_y)

        # Верхний составной отрезок Aa+Bb — две соседние цветные части.
        empty[6] = visual_segments_trace(
            [(top_start, top_split)], "Aa", red, 9
        )
        empty[7] = visual_segments_trace(
            [(top_split, top_end)], "Bb", purple, 9
        )

        # Нижний отрезок Cc начинается точно под началом Aa.
        empty[8] = visual_segments_trace(
            [(bottom_start, bottom_end)], "Cc", gold, 9
        )

        # Вертикальные отметки начала и правых концов.
        # Они помогают сразу сравнить, совпадают ли конечные точки.
        marker_xs = [
            (start_x, lower_y - 0.20, upper_y + 0.20),
            (upper_end_x, upper_y - 0.20, upper_y + 0.20),
            (lower_end_x, lower_y - 0.20, lower_y + 0.20),
        ]
        marker_xs = [
            (start_x, lower_y - 0.20, upper_y + 0.20),
            (upper_end_x, upper_y - 0.20, upper_y + 0.20),
            (lower_end_x, lower_y - 0.20, lower_y + 0.20),
        ]

        marker_x = [marker_xs[0][0], marker_xs[0][0], None]
        marker_y = [marker_xs[0][1], marker_xs[0][2], None]
        for x_mark, y_low, y_high in marker_xs[1:]:
            marker_x.extend([x_mark, x_mark, None])
            marker_y.extend([y_low, y_high, None])

        empty[9] = go.Scatter(
            x=marker_x,
            y=marker_y,
            mode="lines",
            line=dict(color="#555555", width=2, dash="dash"),
            hoverinfo="skip",
            showlegend=False,
        )

        # В невписанном случае показываем промежуток между концом Cc
        # и концом суммы Aa+Bb. Для вписанного случая этот промежуток нулевой.
        if not geometry["is_cyclic"]:
            empty[10] = go.Scatter(
                x=[lower_end_x, upper_end_x],
                y=[0.0, 0.0],
                mode="lines",
                line=dict(color="#555555", width=3, dash="dot"),
                hoverinfo="skip",
                showlegend=False,
            )

        # Подписи не закрывают линии: Aa и Bb над верхней строкой,
        # Cc над нижней, а разность — между строками.
        label_x = [
            start_x + length_Aa / 2,
            split_x + length_Bb / 2,
            start_x + length_Cc / 2,
        ]
        label_y = [
            upper_y + 0.34,
            upper_y + 0.34,
            lower_y + 0.34,
        ]
        label_text = ["Aa", "Bb", "Cc"]
        label_colors = [red, purple, gold]

        if geometry["is_cyclic"]:
            label_x.append(upper_end_x)
            label_y.append(0.0)
            label_text.append("правые концы совпадают")
            label_colors.append("#333333")
        else:
            difference = total_upper - lower_length
            label_x.append((lower_end_x + upper_end_x) / 2)
            label_y.append(0.0)
            label_text.append(f"разность = {difference:.3f}")
            label_colors.append("#333333")

        empty[13] = visual_point_labels_trace([], [])
        empty[14] = go.Scatter(
            x=label_x,
            y=label_y,
            text=label_text,
            mode="text",
            textposition="middle center",
            textfont=dict(size=15, color=label_colors, family="Arial"),
            hoverinfo="skip",
            showlegend=False,
        )

    return empty


def visual_animation_figure(geometry):
    """Создаёт Plotly-анимацию с Play/Pause и ползунком из восьми этапов."""
    final_title = (
        "8. Сравнение длин: Aa + Bb = Cc"
        if geometry["is_cyclic"]
        else "8. Сравнение длин: Aa + Bb > Cc"
    )
    titles = [
        "1. Исходный четырёхугольник P-Q-R-S",
        "2. Выделяем три треугольника",
        "3. Увеличиваем их в a, b и c раз",
        "4. Одинаковые произведения выделены одинаковыми цветами",
        "5. Совмещаем стороны ba и ab",
        "6. Совмещаем ca с ac и cb с bc; углы при Q совпадают",
        "7. Остаточная фигура XUV: треугольник или прямая",
        final_title,
    ]

    # Для каждого кадра строим диапазон координат; у всех кадров одинаковый
    # масштаб осей, но центр и границы могут смещаться вместе с фигурами.
    orig = geometry["original_display"]
    stage_points = {
        0: orig + (geometry["circle_display"] or []),
        1: [p for tri in geometry["raw_separate"] for p in tri],
        2: [p for tri in geometry["scaled_separate"] for p in tri],
        3: [p for tri in geometry["scaled_separate"] for p in tri],
        4: [p for tri in geometry["assembled_display"][:2] for p in tri]
             + geometry["detached_third"],
        5: [p for tri in geometry["assembled_display"] for p in tri],
        6: list(geometry["residual_display"].values()),
        7: [
            (0.0, 1.45),
            (7.0, 1.45),
            (0.0, -1.45),
            (
                7.0 * geometry["products"]["Cc"]
                / max(
                    geometry["products"]["Aa"] + geometry["products"]["Bb"],
                    geometry["products"]["Cc"],
                    1e-12,
                ),
                -1.45,
            ),
        ],
    }

    def axis_ranges(points):
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        span = max(max(xs) - min(xs), max(ys) - min(ys), 1.0)
        cx = (max(xs) + min(xs)) / 2
        cy = (max(ys) + min(ys)) / 2
        half = span / 2 + 0.8
        return [cx - half, cx + half], [cy - half, cy + half]

    frame_list = []
    initial_data = None
    for stage in range(8):
        x_range, y_range = axis_ranges(stage_points[stage])
        # На финальном кадре дополнительно показываем итоговую формулу прямо
        # над остаточной фигурой; на предыдущих кадрах аннотаций нет.
        annotations = []
        if stage == 7:
            formula_text = "<b>Aa + Bb = Cc</b>" if geometry["is_cyclic"] else "<b>Aa + Bb &gt; Cc</b>"
            annotations = [dict(
                x=0.5, y=0.96, xref="paper", yref="paper",
                text=formula_text, showarrow=False,
                font=dict(size=20, color="#222222"),
            )]

        frame_list.append(go.Frame(
            name=f"step_{stage + 1}",
            data=visual_animation_frame(geometry, stage),
            traces=list(range(15)),
            layout=go.Layout(
                title=titles[stage],
                xaxis=dict(range=x_range, scaleanchor="y", scaleratio=1),
                yaxis=dict(range=y_range),
                annotations=annotations,
            ),
        ))
        if stage == 0:
            initial_data = visual_animation_frame(geometry, 0)

    fig = go.Figure(data=initial_data, frames=frame_list)
    x_range, y_range = axis_ranges(stage_points[0])

    fig.update_layout(
        title=titles[0],
        height=650,
        template="plotly_white",
        margin=dict(l=25, r=25, t=75, b=115),
        showlegend=False,
        xaxis=dict(range=x_range, scaleanchor="y", scaleratio=1, visible=False),
        yaxis=dict(range=y_range, visible=False),
        annotations=[],
        updatemenus=[dict(
            type="buttons",
            showactive=False,
            x=0.02, y=-0.15,
            xanchor="left", yanchor="top",
            buttons=[
                dict(
                    label="▶ Воспроизвести",
                    method="animate",
                    args=[None, {
                        "frame": {"duration": 1500, "redraw": True},
                        "transition": {"duration": 650},
                        "fromcurrent": True,
                        "mode": "immediate",
                    }],
                ),
                dict(
                    label="Ⅱ Пауза",
                    method="animate",
                    args=[[None], {
                        "frame": {"duration": 0, "redraw": False},
                        "transition": {"duration": 0},
                        "mode": "immediate",
                    }],
                ),
            ],
        )],
        sliders=[dict(
            active=0,
            x=0.20, y=-0.15, len=0.77,
            currentvalue=dict(prefix="Этап: ", visible=True),
            pad=dict(t=35),
            steps=[dict(
                method="animate",
                label=str(i + 1),
                args=[[f"step_{i + 1}"], {
                    "mode": "immediate",
                    "frame": {"duration": 0, "redraw": True},
                    "transition": {"duration": 0},
                }],
            ) for i in range(8)],
        )],
    )
    return fig


def tab_visual_proof():
    """Первая вкладка: сравнение вписанного и невписанного случаев через анимацию."""
    st.subheader("Визуальное доказательство теоремы Птолемея")
    st.markdown(
        "Берём три треугольника исходного четырёхугольника, увеличиваем их "
        "в **a**, **b** и **c** раз и совмещаем равные отрезки. "
        "Последовательность одинакова для обоих случаев; меняется только "
        "исходный четырёхугольник и конечный результат."
    )

    mode = st.radio(
        "Исходная фигура",
        ["Вписанный четырёхугольник", "Невписанный выпуклый четырёхугольник"],
        horizontal=True,
        key="visual_proof_mode",
    )

    changed = (
        "visual_proof_saved_mode" not in st.session_state
        or st.session_state["visual_proof_saved_mode"] != mode
    )
    if changed:
        st.session_state["visual_proof_points"] = (
            visual_random_cyclic_quad()
            if mode == "Вписанный четырёхугольник"
            else visual_random_noncyclic_quad()
        )
        st.session_state["visual_proof_saved_mode"] = mode

    if st.button("Сгенерировать другой четырёхугольник", key="new_visual_proof"):
        st.session_state["visual_proof_points"] = (
            visual_random_cyclic_quad()
            if mode == "Вписанный четырёхугольник"
            else visual_random_noncyclic_quad()
        )

    points = st.session_state["visual_proof_points"]
    geometry = visual_proof_geometry(points)
    a, b, A, B, c, C = (
        geometry["lengths"][name] for name in ("a", "b", "A", "B", "c", "C")
    )

    with st.expander("Обозначения исходного четырёхугольника", expanded=True):
        st.markdown("Вершины идут по порядку **P–Q–R–S**.")
        st.latex(r"a=PQ,\quad b=QR,\quad A=RS,\quad B=SP")
        st.latex(r"c=QS,\quad C=PR")
        st.markdown("Из него выделяются три треугольника:")
        st.latex(r"a\cdot\triangle QRS,\qquad b\cdot\triangle PQS,\qquad c\cdot\triangle PQR")
        st.markdown("Совмещаем пары равных отрезков:")
        st.latex(r"ba=ab,\qquad ca=ac,\qquad cb=bc")
        st.markdown("Остаются три отрезка:")
        st.latex(r"Aa=aA,\qquad Bb=bB,\qquad Cc=cC")

    st.caption(
        "На 7-м этапе показана остаточная фигура в исходной геометрической сборке. "
        "На 8-м этапе отрезки переносятся на две горизонтальные строки только "
        "для сравнения длин: сверху последовательно расположены Aa и Bb, "
        "снизу — Cc. Все длины при переносе сохраняются."
    )

    fig = visual_animation_figure(geometry)
    st.plotly_chart(
        fig,
        use_container_width=True,
        config={
            "displaylogo": False,
            "scrollZoom": True,
            "responsive": True,
            "toImageButtonOptions": {
                "format": "png",
                "filename": "vizualnoe_dokazatelstvo_ptolemeia",
                "scale": 2,
            },
        },
        key="visual_proof_animation",
    )

    # Подписи сторон размещены под анимацией, а не поверх отрезков.
    # Цвета легенды совпадают с цветами линий на каждом этапе.
    st.markdown("#### Цветовая легенда равных отрезков")
    legend_row_1 = st.columns(3)
    legend_items_1 = [
        ("#2563EB", "ba = ab", "Совмещаемые стороны первого и второго треугольников"),
        ("#159447", "ca = ac", "Диагональ первого и сторона третьего треугольника"),
        ("#E28A18", "cb = bc", "Диагональ второго и сторона третьего треугольника"),
    ]
    for column, (color, label, explanation) in zip(legend_row_1, legend_items_1):
        with column:
            st.markdown(
                f"<span style='display:inline-block;width:14px;height:14px;"
                f"background:{color};border-radius:3px;margin-right:7px;"
                f"vertical-align:middle'></span><b>{label}</b>",
                unsafe_allow_html=True,
            )
            st.caption(explanation)

    st.markdown("#### Оставшиеся отрезки")
    legend_row_2 = st.columns(3)
    legend_items_2 = [
        ("#C62828", "Aa = a·A"),
        ("#8E44AD", "Bb = b·B"),
        ("#B7791F", "Cc = c·C"),
    ]
    for column, (color, label) in zip(legend_row_2, legend_items_2):
        with column:
            st.markdown(
                f"<span style='display:inline-block;width:14px;height:14px;"
                f"background:{color};border-radius:3px;margin-right:7px;"
                f"vertical-align:middle'></span><b>{label}</b>",
                unsafe_allow_html=True,
            )

    st.info(
        "В первом кадре обозначения исходных сторон такие: "
        "a = PQ, b = QR, A = RS, B = SP; диагонали c = QS и C = PR. "
        "В последующих кадрах цвет показывает, какие произведения длин совпадают."
    )

    st.markdown("**Что показывает восьмой этап?**")
    st.write(
        "Отрезки Aa и Bb перенесены наверх и поставлены последовательно, "
        "а Cc перенесён вниз. Обе строки начинаются на одной вертикали. "
        "Для вписанного четырёхугольника правые концы совпадают. "
        "Для невписанного верхняя сумма Aa + Bb выступает вправо."
    )

    # Показываем три остаточные длины в исходном масштабе (не в масштабе рисунка).
    products = geometry["products"]
    ca, cb, cc = st.columns(3)
    ca.metric("Aa = a·A", f"{products['Aa']:.6f}")
    cb.metric("Bb = b·B", f"{products['Bb']:.6f}")
    cc.metric("Cc = c·C", f"{products['Cc']:.6f}")

    st.markdown("### Заключительный результат")
    if geometry["is_cyclic"]:
        st.success(
            "Вписанный случай: после совмещения X, U и V лежат на одной прямой. "
            "Остаточная треугольная фигура вырождается в отрезок."
        )
        st.latex(r"Aa+Bb=Cc")
        st.write(
            f"{products['Aa']:.6f} + {products['Bb']:.6f} "
            f"= {products['Cc']:.6f}"
        )
    else:
        st.info(
            "Невписанный выпуклый случай: после совмещения отрезки "
            "Aa, Bb и Cc образуют невырожденный треугольник."
        )
        st.latex(r"Aa+Bb>Cc")
        st.write(
            f"{products['Aa']:.6f} + {products['Bb']:.6f} "
            f"> {products['Cc']:.6f}"
        )

    st.markdown("### Почему совпадает угол третьего треугольника?")
    st.write(
        "Диагональ QS делит угол PQR на два угла: ∠RQS и ∠SQP. "
        "После совмещения первого и второго треугольников отрезки ca и cb "
        "образуют сумму этих углов. В третьем треугольнике угол между "
        "сторонами ac и bc равен исходному ∠RQP. Поэтому третий треугольник "
        "можно совместить по двум сторонам и углу между ними."
    )
    st.latex(r"\angle RQS+\angle SQP=\angle RQP")

    with st.expander("Подробная последовательность построения"):
        st.markdown(
            """
            1. **Исходный четырёхугольник.** Вершины идут в порядке P–Q–R–S; стороны обозначены a, b, A, B, диагонали — c и C.
            2. **Выделяем три треугольника.** Берём ΔQRS, ΔPQS и ΔPQR.
            3. **Масштабируем.** Первый треугольник увеличиваем в a раз, второй — в b раз, третий — в c раз.
            4. **Выделяем совпадающие произведения.** Получаем пары ba=ab, ca=ac, cb=bc; каждая пара имеет одинаковый цвет.
            5. **Совмещаем первый и второй треугольники.** Накладываем равные стороны ba и ab. Оставшиеся направления ca и cb образуют угол, равный ∠RQP.
            6. **Совмещаем третий треугольник.** Его стороны ac и bc совпадают соответственно с ca и cb, потому что совпадают две стороны и угол между ними.
            7. **Рассматриваем остаток.** Остаются отрезки Aa, Bb и Cc. Их длины равны соответственно aA, bB и cC.
            8. **Сравниваем два случая.** Для вписанного четырёхугольника остаток вырождается в прямой отрезок: Aa+Bb=Cc. Для невписанного выпуклого четырёхугольника остаётся треугольник: Aa+Bb>Cc.
            """
        )

# ============================================================
# 9. ГЛАВНОЕ МЕНЮ: ШЕСТЬ РАЗДЕЛОВ
# ============================================================

tabs = st.tabs([
    "Визуальное доказательство",
    "Теорема Птолемея",
    "Неравенство Птолемея",
    "Перемещение вершины",
    "Теорема Пифагора",
    "Синус суммы и разности",
])

with tabs[0]:
    tab_visual_proof()
with tabs[1]:
    tab_theorem()
with tabs[2]:
    tab_inequality()
with tabs[3]:
    tab_moving()
with tabs[4]:
    tab_pythagoras()
with tabs[5]:
    tab_trigonometry()

st.divider()
st.caption(
    "Учебная математическая модель. Численные эксперименты иллюстрируют "
    "закономерности и дополняют, но не заменяют строгие доказательства."
)
