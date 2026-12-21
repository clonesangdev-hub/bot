try:
    from .config import CANVAS_WIDTH, CANVAS_HEIGHT
except ImportError:
    from config import CANVAS_WIDTH, CANVAS_HEIGHT
def X(frac):
    return round(frac * CANVAS_WIDTH)
def Y(frac):
    return round(frac * CANVAS_HEIGHT)
TOP_BAR = {
    "x0": X(0.027), "y0": Y(0.028), "x1": X(0.973), "y1": Y(0.062),
    "chip_linhthach_x": X(0.065),
    "chip_truluc_x": X(0.460),
    "tongmon_right_x": X(0.955),
}
COMBAT_BANNER = {
    "cx": X(0.5), "cy": Y(0.088), "w": X(0.400), "h": Y(0.028),
}
NAME_POS = {"cx": X(0.5), "cy": Y(0.140), "font_frac": 0.028}
REALM_PILL = {"cx": X(0.5), "cy": Y(0.192), "w": X(0.430), "h": Y(0.028)}
MODEL_AREA = {"cx": X(0.5), "cy": Y(0.475), "w": X(0.560), "h": Y(0.510)}
STAT_BOX = {
    "w": X(0.226), "h": Y(0.052),
    "left_cx": X(0.161),
    "right_cx": X(0.839),
    "row_cy": [Y(0.263), Y(0.352), Y(0.441), Y(0.530), Y(0.619)],
}
LINK_LINE = {
    "width": 2,
    "glow_blur": 6,
    "glow_alpha": 160,
    "node_r_start": 3,
    "node_r_end": 5,
    "stub_frac": 0.028,
    "anchor_frac": 0.155,
    "converge_frac": 0.35,
}
EQUIP_ROW = {
    "cy": Y(0.800), "w": X(0.250), "h": Y(0.048),
    "centers": [X(0.212), X(0.5), X(0.788)],
}
HP_BAR = {"x0": X(0.048), "x1": X(0.952), "cy": Y(0.868), "h": Y(0.018)}
MP_BAR = {
    "icon_cx": X(0.088), "icon_cy": Y(0.902),
    "x0": X(0.048), "x1": X(0.952), "cy": Y(0.910), "h": Y(0.015),
}
BOTTOM_NAV = {
    "x0": X(0.027), "y0": Y(0.935), "x1": X(0.973), "y1": Y(0.995),
    "centers": [X(0.125), X(0.3125), X(0.5), X(0.6875), X(0.875)],
    "cy": Y(0.965),
}