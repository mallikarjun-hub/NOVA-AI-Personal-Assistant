"""Nine original NOVA animated avatar variants (adapted from submitted project)."""
import math
from PySide6.QtCore import Qt, QTimer, QPointF, QRectF
from PySide6.QtGui import QPainter, QPen, QColor, QRadialGradient
from PySide6.QtWidgets import QWidget, QSizePolicy

class AnimatedAvatar(QWidget):

    """
    Animated NOVA avatar.

    Available modes:

        elastic
        orb
        wave
        pulse
        holo
        infinity
        aurora
        star
        neural
    """

    def __init__(
        self,
        avatar_type="elastic",
        parent=None
    ):

        super().__init__(parent)

        self.avatar_type = avatar_type

        self.phase = 0.0

        self.rotation = 0.0

        self.setMinimumSize(
            80,
            80
        )

        self.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Expanding
        )

        # Animation timer

        self.animation_timer = QTimer(
            self
        )

        self.animation_timer.timeout.connect(
            self.animate
        )

        self.animation_timer.start(
            30
        )

    # --------------------------------------------------------
    # CHANGE AVATAR
    # --------------------------------------------------------

    def set_avatar(
        self,
        avatar_type
    ):

        self.avatar_type = avatar_type

        self.phase = 0.0

        self.rotation = 0.0

        self.update()

    # --------------------------------------------------------
    # ANIMATION
    # --------------------------------------------------------

    def animate(self):

        self.phase += 0.055

        self.rotation += 1.4

        if self.phase > math.pi * 2:

            self.phase -= math.pi * 2

        if self.rotation > 360:

            self.rotation -= 360

        self.update()

    # --------------------------------------------------------
    # PAINT
    # --------------------------------------------------------

    def paintEvent(
        self,
        event
    ):

        painter = QPainter(
            self
        )

        painter.setRenderHint(
            QPainter.Antialiasing,
            True
        )

        painter.setRenderHint(
            QPainter.SmoothPixmapTransform,
            True
        )

        width = self.width()

        height = self.height()

        center = QPointF(
            width / 2,
            height / 2
        )

        size = min(
            width,
            height
        )

        painter.setPen(
            Qt.NoPen
        )

        # Transparent background

        painter.setBrush(
            Qt.NoBrush
        )

        if self.avatar_type == "elastic":

            self.draw_elastic(
                painter,
                center,
                size
            )

        elif self.avatar_type == "orb":

            self.draw_orb(
                painter,
                center,
                size
            )

        elif self.avatar_type == "wave":

            self.draw_wave(
                painter,
                center,
                size
            )

        elif self.avatar_type == "pulse":

            self.draw_pulse(
                painter,
                center,
                size
            )

        elif self.avatar_type == "holo":

            self.draw_holo(
                painter,
                center,
                size
            )

        elif self.avatar_type == "infinity":

            self.draw_infinity(
                painter,
                center,
                size
            )

        elif self.avatar_type == "aurora":

            self.draw_aurora(
                painter,
                center,
                size
            )

        elif self.avatar_type == "star":

            self.draw_star(
                painter,
                center,
                size
            )

        elif self.avatar_type == "neural":

            self.draw_neural(
                painter,
                center,
                size
            )

        painter.end()

    # ========================================================
    # ELASTIC RING
    # ========================================================

    def draw_elastic(
        self,
        painter,
        center,
        size
    ):

        pulse = (
            math.sin(self.phase)
            * 4
        )

        radius = (
            size * 0.30
            + pulse
        )

        # Outer glow rings

        for i in range(5):

            r = (
                radius
                + 7
                + i * 5
            )

            alpha = max(
                10,
                45 - i * 7
            )

            painter.setPen(
                QPen(
                    QColor(
                        40,
                        100,
                        255,
                        alpha
                    ),
                    1.5
                )
            )

            painter.drawEllipse(
                center,
                r,
                r
            )

        # Main ring

        rect = QRectF(
            center.x() - radius,
            center.y() - radius,
            radius * 2,
            radius * 2
        )

        # Blue section

        painter.setPen(
            QPen(
                QColor(
                    0,
                    190,
                    255
                ),
                6
            )
        )

        painter.drawArc(
            rect,
            200 * 16,
            210 * 16
        )

        # Purple section

        painter.setPen(
            QPen(
                QColor(
                    225,
                    30,
                    255
                ),
                6
            )

        )

        painter.drawArc(
            rect,
            25 * 16,
            95 * 16
        )

        # Moving highlight

        angle = (
            self.phase
            * 180
            / math.pi
        )

        rad = (
            angle
            * math.pi
            / 180
        )

        x = (
            center.x()
            + math.cos(rad)
            * radius
        )

        y = (
            center.y()
            - math.sin(rad)
            * radius
        )

        painter.setBrush(
            QColor(
                255,
                255,
                255,
                230
            )
        )

        painter.setPen(
            Qt.NoPen
        )

        painter.drawEllipse(
            QPointF(
                x,
                y
            ),
            4,
            4
        )

        # Inner orb

        gradient = QRadialGradient(
            center,
            radius * 0.75
        )

        gradient.setColorAt(
            0.0,
            QColor(
                30,
                80,
                150,
                180
            )
        )

        gradient.setColorAt(
            1.0,
            QColor(
                5,
                10,
                30,
                20
            )
        )

        painter.setBrush(
            gradient
        )

        painter.drawEllipse(
            center,
            radius * 0.62,
            radius * 0.62
        )

    # ========================================================
    # ORB
    # ========================================================

    def draw_orb(
        self,
        painter,
        center,
        size
    ):

        float_y = (
            math.sin(self.phase)
            * 5
        )

        orb_center = QPointF(
            center.x(),
            center.y() + float_y
        )

        radius = (
            size * 0.29
        )

        glow = QRadialGradient(
            orb_center,
            radius * 1.6
        )

        glow.setColorAt(
            0.0,
            QColor(
                0,
                190,
                255,
                150
            )
        )

        glow.setColorAt(
            0.55,
            QColor(
                0,
                90,
                220,
                60
            )
        )

        glow.setColorAt(
            1.0,
            QColor(
                0,
                0,
                0,
                0
            )
        )

        painter.setBrush(
            glow
        )

        painter.drawEllipse(
            orb_center,
            radius * 1.6,
            radius * 1.6
        )

        orb_gradient = QRadialGradient(
            QPointF(
                orb_center.x() - radius * 0.35,
                orb_center.y() - radius * 0.40
            ),
            radius * 1.4
        )

        orb_gradient.setColorAt(
            0.0,
            QColor(
                170,
                245,
                255
            )
        )

        orb_gradient.setColorAt(
            0.3,
            QColor(
                30,
                190,
                255
            )
        )

        orb_gradient.setColorAt(
            0.75,
            QColor(
                10,
                70,
                170
            )
        )

        orb_gradient.setColorAt(
            1.0,
            QColor(
                3,
                15,
                60
            )
        )

        painter.setBrush(
            orb_gradient
        )

        painter.drawEllipse(
            orb_center,
            radius,
            radius
        )

        # Shine

        painter.setBrush(
            QColor(
                255,
                255,
                255,
                210
            )
        )

        painter.drawEllipse(
            QPointF(
                orb_center.x()
                - radius * 0.35,
                orb_center.y()
                - radius * 0.42
            ),
            radius * 0.10,
            radius * 0.10
        )

    # ========================================================
    # NEON WAVE
    # ========================================================

    def draw_wave(
        self,
        painter,
        center,
        size
    ):

        width = size * 0.75

        height = size * 0.35

        points = []

        for i in range(80):

            x = (
                center.x()
                - width / 2
                + width * i / 79
            )

            value = math.sin(
                i * 0.18
                + self.phase * 2
            )

            y = (
                center.y()
                + value * height * 0.55
            )

            points.append(
                QPointF(
                    x,
                    y
                )
            )

        painter.setPen(
            QPen(
                QColor(
                    0,
                    210,
                    255
                ),
                4
            )
        )

        for i in range(
            len(points) - 1
        ):

            painter.drawLine(
                points[i],
                points[i + 1]
            )

        # Purple second wave

        painter.setPen(
            QPen(
                QColor(
                    230,
                    20,
                    255
                ),
                3
            )

        )

        for i in range(79):

            x1 = points[i].x()

            x2 = points[i + 1].x()

            y1 = (
                center.y()
                + math.sin(
                    i * 0.18
                    + self.phase * 2
                    + 1.2
                )
                * height
                * 0.40
            )

            y2 = (
                center.y()
                + math.sin(
                    (i + 1) * 0.18
                    + self.phase * 2
                    + 1.2
                )
                * height
                * 0.40
            )

            painter.drawLine(
                QPointF(
                    x1,
                    y1
                ),
                QPointF(
                    x2,
                    y2
                )
            )

    # ========================================================
    # PULSE CORE
    # ========================================================

    def draw_pulse(
        self,
        painter,
        center,
        size
    ):

        pulse = (
            math.sin(self.phase)
            + 1
        ) / 2

        radius = (
            size * 0.18
            + pulse * size * 0.07
        )

        for i in range(6):

            r = (
                radius
                + i * 7
            )

            alpha = (
                100
                - i * 14
            )

            painter.setPen(
                QPen(
                    QColor(
                        20,
                        100,
                        255,
                        alpha
                    ),
                    2
                )
            )

            painter.drawEllipse(
                center,
                r,
                r
            )

        gradient = QRadialGradient(
            center,
            radius
        )

        gradient.setColorAt(
            0.0,
            QColor(
                230,
                255,
                255
            )
        )

        gradient.setColorAt(
            0.2,
            QColor(
                0,
                220,
                255
            )
        )

        gradient.setColorAt(
            0.65,
            QColor(
                20,
                90,
                255
            )
        )

        gradient.setColorAt(
            1.0,
            QColor(
                0,
                20,
                90
            )
        )

        painter.setBrush(
            gradient
        )

        painter.setPen(
            Qt.NoPen
        )

        painter.drawEllipse(
            center,
            radius,
            radius
        )

    # ========================================================
    # HOLO SPHERE
    # ========================================================

    def draw_holo(
        self,
        painter,
        center,
        size
    ):

        radius = size * 0.30

        painter.setPen(
            QPen(
                QColor(
                    0,
                    190,
                    255,
                    220
                ),
                2
            )
        )

        painter.setBrush(
            Qt.NoBrush
        )

        painter.drawEllipse(
            center,
            radius,
            radius
        )

        # Latitude lines

        for i in range(
            -3,
            4
        ):

            offset = (
                i
                * radius
                * 0.18
            )

            ellipse_width = (
                radius
                * math.sqrt(
                    max(
                        0.1,
                        1
                        - (
                            offset
                            / radius
                        ) ** 2
                    )
                )
            )

            painter.drawEllipse(
                QPointF(
                    center.x(),
                    center.y()
                    + offset
                ),
                ellipse_width,
                radius * 0.12
            )

        # Longitude

        for i in range(
            6
        ):

            angle = (
                self.rotation
                + i * 30
            )

            rad = (
                angle
                * math.pi
                / 180
            )

            horizontal = (
                math.cos(rad)
            )

            painter.drawEllipse(
                center,
                abs(horizontal)
                * radius,
                radius
            )

        painter.setBrush(
            QColor(
                0,
                160,
                255,
                70
            )
        )

        painter.drawEllipse(
            center,
            radius * 0.9,
            radius * 0.9
        )

    # ========================================================
    # INFINITY
    # ========================================================

    def draw_infinity(
        self,
        painter,
        center,
        size
    ):

        width = size * 0.62

        height = size * 0.34

        points = []

        for i in range(
            120
        ):

            t = (
                i
                / 119
                * math.pi
                * 2
            )

            x = (
                center.x()
                + width
                * math.sin(t)
            )

            y = (
                center.y()
                + height
                * math.sin(2 * t)
            )

            points.append(
                QPointF(
                    x,
                    y
                )
            )

        painter.setPen(
            QPen(
                QColor(
                    20,
                    150,
                    255
                ),
                5
            )
        )

        for i in range(
            len(points) - 1
        ):

            painter.drawLine(
                points[i],
                points[i + 1]
            )

        # Moving light

        index = int(
            (
                self.phase
                / (math.pi * 2)
            )
            * len(points)
        ) % len(points)

        point = points[
            index
        ]

        painter.setBrush(
            QColor(
                255,
                255,
                255
            )
        )

        painter.setPen(
            Qt.NoPen
        )

        painter.drawEllipse(
            point,
            5,
            5
        )

    # ========================================================
    # AURORA
    # ========================================================

    def draw_aurora(
        self,
        painter,
        center,
        size
    ):

        width = size * 0.75

        for wave_index in range(
            3
        ):

            points = []

            for i in range(
                70
            ):

                x = (
                    center.x()
                    - width / 2
                    + width * i / 69
                )

                y = (
                    center.y()
                    + math.sin(
                        i * 0.15
                        + self.phase
                        + wave_index
                    )
                    * size
                    * 0.12
                    + (
                        wave_index - 1
                    )
                    * 12
                )

                points.append(
                    QPointF(
                        x,
                        y
                    )
                )

            colors = [
                QColor(
                    0,
                    220,
                    180
                ),
                QColor(
                    80,
                    80,
                    255
                ),
                QColor(
                    230,
                    30,
                    220
                )
            ]

            painter.setPen(
                QPen(
                    colors[
                        wave_index
                    ],
                    5
                )
            )

            for i in range(
                len(points) - 1
            ):

                painter.drawLine(
                    points[i],
                    points[i + 1]
                )

    # ========================================================
    # STAR CORE
    # ========================================================

    def draw_star(
        self,
        painter,
        center,
        size
    ):

        pulse = (
            math.sin(
                self.phase * 2
            )
            + 1
        ) / 2

        rays = 16

        inner = (
            size * 0.08
        )

        outer = (
            size * (
                0.22
                + pulse * 0.07
            )
        )

        painter.setPen(
            QPen(
                QColor(
                    30,
                    130,
                    255,
                    120
                ),
                2
            )
        )

        for i in range(
            rays
        ):

            angle = (
                i
                * math.pi
                * 2
                / rays
                + self.phase
            )

            x1 = (
                center.x()
                + math.cos(angle)
                * inner
            )

            y1 = (
                center.y()
                + math.sin(angle)
                * inner
            )

            x2 = (
                center.x()
                + math.cos(angle)
                * outer
            )

            y2 = (
                center.y()
                + math.sin(angle)
                * outer
            )

            painter.drawLine(
                QPointF(
                    x1,
                    y1
                ),
                QPointF(
                    x2,
                    y2
                )
            )

        gradient = QRadialGradient(
            center,
            outer
        )

        gradient.setColorAt(
            0.0,
            QColor(
                255,
                255,
                255
            )
        )

        gradient.setColorAt(
            0.2,
            QColor(
                60,
                190,
                255
            )
        )

        gradient.setColorAt(
            1.0,
            QColor(
                10,
                40,
                150,
                20
            )
        )

        painter.setBrush(
            gradient
        )

        painter.setPen(
            Qt.NoPen
        )

        painter.drawEllipse(
            center,
            outer * 0.45,
            outer * 0.45
        )

    # ========================================================
    # NEURAL NET
    # ========================================================

    def draw_neural(
        self,
        painter,
        center,
        size
    ):

        positions = []

        layers = [
            [-0.28, 0],
            [-0.14, -0.16, 0.16],
            [0, -0.20, 0.20],
            [0.14, -0.16, 0.16],
            [0.28]
        ]

        for layer_index, values in enumerate(
            layers
        ):

            x = (
                center.x()
                + (
                    layer_index - 2
                )
                * size
                * 0.15
            )

            layer_positions = []

            for value in values:

                y = (
                    center.y()
                    + value
                    * size
                )

                # subtle movement

                y += (
                    math.sin(
                        self.phase
                        + layer_index
                        + value * 5
                    )
                    * 2
                )

                point = QPointF(
                    x,
                    y
                )

                layer_positions.append(
                    point
                )

            positions.append(
                layer_positions
            )

        # Connections

        painter.setPen(
            QPen(
                QColor(
                    20,
                    130,
                    255,
                    90
                ),
                1.5
            )
        )

        for i in range(
            len(positions) - 1
        ):

            for p1 in positions[i]:

                for p2 in positions[i + 1]:

                    painter.drawLine(
                        p1,
                        p2
                    )

        # Nodes

        for layer in positions:

            for point in layer:

                painter.setBrush(
                    QColor(
                        0,
                        190,
                        255
                    )
                )

                painter.setPen(
                    QPen(
                        QColor(
                            80,
                            230,
                            255
                        ),
                        1
                    )
                )

                painter.drawEllipse(
                    point,
                    5,
                    5
                )


# ============================================================
# VOICE INPUT WORKER
# ============================================================

