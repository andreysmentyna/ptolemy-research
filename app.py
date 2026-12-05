"""Геометрическая лаборатория: веб-версия исследовательского проекта.

Пять разделов:
1. Теорема Птолемея.
2. Неравенство Птолемея.
3. Перемещение четвёртой вершины и график Δ(x_D).
4. Теорема Пифагора как частный случай.
5. Геометрические выводы формул синуса суммы и разности.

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
# 8. ГЛАВНОЕ МЕНЮ: ПЯТЬ РАЗДЕЛОВ
# ============================================================

tabs = st.tabs([
    "Теорема Птолемея",
    "Неравенство Птолемея",
    "Перемещение вершины",
    "Теорема Пифагора",
    "Синус суммы и разности",
])

with tabs[0]:
    tab_theorem()
with tabs[1]:
    tab_inequality()
with tabs[2]:
    tab_moving()
with tabs[3]:
    tab_pythagoras()
with tabs[4]:
    tab_trigonometry()

st.divider()
st.caption(
    "Учебная математическая модель. Численные эксперименты иллюстрируют "
    "закономерности и дополняют, но не заменяют строгие доказательства."
)
