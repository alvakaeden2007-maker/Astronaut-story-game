"""
Room-by-room layout. Rooms are sized so every group has walking room around it (~3.5+ studs of
clear floor along the paths a person takes through the room).

  ground  Living 19x19 (fireplace wall)   | Hall 9.5 (stairs) | Office 17x15
          Dining 19x13 (table for eight)  |                   | Kitchen 17x17 (L run, island, bistro table)
  upper   Master 19x20 (king bed, reading nook)  | Landing | Kid's room 17x15
          Master bath 11x12 | Hall bath 7.5x12   |         | Guest room 17x17
"""

import math

from . import fixtures as fx
from . import furniture as fu
from .core import CEIL0, CEIL1, EXT, F0, F1, IN_X, IN_Y, place, room_at
from .shell import WINDOWS

G, GF, U, UF = "Ground", "GroundFurniture", "Upper", "UpperFurniture"


def P(name, layer, x, y, z, k=0.0, room=None):
    return place(name, layer, x, y, z, k, room=room)


def living():
    r = "Living"
    fp = P("Fireplace", GF, -IN_X, -7.0, F0, 1, r)
    fu.fireplace(fp, "Paint_Greige", CEIL0 - F0)
    fu.tv(P("TV", GF, -IN_X + 2.2, -7.0, F0 + 7.6, 1, r), 6.0)
    fu.rug(P("Rug", GF, -15.5, -7.0, F0, 0, r), 12.0, 13.0, "Rug_Persian")
    fu.sofa(P("Sofa", GF, -9.3, -7.0, F0, 3, r), 8.6, 3.6)
    fu.coffee_table(P("CoffeeTable", GF, -15.4, -7.0, F0, 1, r), 5.0, 2.5)
    fu.armchair(P("Armchair", GF, -17.0, -13.0, F0, 2, r), "Fabric_Mustard", pillow_mat="Fabric_Navy")
    fu.armchair(P("Armchair", GF, -17.0, -1.1, F0, 0, r), "Fabric_Mustard", pillow_mat="Fabric_Navy")
    fu.side_table(P("SideTable", GF, -9.3, -12.5, F0, 0, r), 0.85)
    fx.table_lamp(GF, (-9.3, -12.5, F0 + 2.3), r)
    fx.floor_lamp(GF, (-21.8, -15.2, F0), r)
    fu.plant(P("Plant", GF, -5.6, -15.0, F0, 0, r), "fiddle", 1.0, 3)
    fu.plant(P("Plant", GF, -21.9, 1.9, F0, 0, r), "snake", 1.0, 4)
    fu.bookshelf(P("Bookshelf", GF, -6.5, 2.75 - 0.65, F0, 0, r), 3.6, 8.0, seed=11)
    for x in (-17.5, -9.5):
        for y in (-12.0, -2.0):
            fx.recessed(G, (x, y, CEIL0), r)


def dining():
    r = "Dining"
    cx, cy = -13.5, 9.2
    fu.rug(P("Rug", GF, cx, cy, F0, 0, r), 12.0, 8.0, "Rug_Blue")
    fu.dining_table(P("DiningTable", GF, cx, cy, F0, 0, r), 8.0, 4.0)
    for x in (-16.1, -13.5, -10.9):
        fu.dining_chair(P("Chair", GF, x, cy - 2.55, F0, 2, r))
        fu.dining_chair(P("Chair", GF, x, cy + 2.55, F0, 0, r))
    fu.dining_chair(P("Chair", GF, cx + 4.85, cy, F0, 3, r))
    fx.chandelier(G, (cx, cy, CEIL0), r)
    b = P("Buffet", GF, -IN_X + 0.95, cy, F0, 1, r)
    fu.buffet(b, 7.0, 2.7)
    fx.table_lamp(GF, b.world((-2.6, 0.1, 2.7)), r, base="Brass", h=2.6, shade_r=(0.75, 0.55), energy=50)
    fu.vase_flowers(b, (1.6, 0.1, 2.7), 1.0)
    fu.wall_art(GF, ("y", 3, 1), -6.6, F0 + 5.6, 2.8, 3.6, "Art_Abstract", 0.25, r)
    fu.wall_art(GF, ("x", -4, -1), 14.2, F0 + 5.6, 2.6, 3.4, "Art_Warm", 0.25, r)
    fu.plant(P("Plant", GF, -5.4, 15.2, F0, 0, r), "bushy", 1.1, 5)


def hall():
    r = "Hall"
    c = P("Console", GF, -3.05, 1.0, F0, 1, r)
    fu.console_table(c, 5.0, 1.4, 2.9)
    fx.table_lamp(GF, c.world((-1.5, 0.1, 2.9)), r, base="Pot_Ceramic", h=2.8, shade_r=(0.8, 0.6), energy=55)
    fu.vase_flowers(c, (1.3, 0.0, 2.9), 0.8)
    fu.wall_mirror(GF, ("x", -4, 1), 1.0, F0 + 6.2, 3.0, 3.6, 0.25, r, rounded=True)
    fu.rug(P("Runner", GF, -0.8, -5.0, F0, 0, r), 3.2, 14.0, "Rug_Persian")
    fu.rug(P("DoorMat", GF, 1.0, -14.6, F0, 0, r), 4.6, 2.6, "Rug_Jute")
    b = P("Bench", GF, -3.0, 14.3, F0, 1, r)
    fu.bench(b, 3.4, "Fabric_Navy")
    hooks = P("CoatHooks", GF, -3.75, 14.3, F0 + 6.0, 1, r)
    hooks.box("Wood_Walnut", (3.4, 0.15, 0.5), (0, -0.07, 0), bevel=0.03, seg=2)
    for i, m in enumerate(("Fabric_Rust", None, "Fabric_Navy", None)):
        x = -1.2 + i * 0.8
        hooks.tube("Brass", [(x, -0.1, 0.0), (x, -0.4, 0.0), (x, -0.5, 0.25)], 0.04, seg=6)
        if m:
            hooks.softbox(m, (1.1, 0.5, 2.6), (x, -0.45, -1.3), round_=0.5, puff=0.3, n=5)
    fu.plant(P("Plant", GF, -2.9, -15.2, F0, 0, r), "fiddle", 0.9, 8)
    fx.flush_light(G, (1.0, -11.0, CEIL0), r)
    fx.flush_light(G, (-1.0, 13.5, CEIL0), r, small=True)
    fx.pendant(U, (4.0, 2.0, CEIL1), r, drop=5.5, style="globe", energy=160)


def office():
    r = "Office"
    d = P("Desk", GF, 16.2, -9.0, F0, 1, r)
    fu.desk(d, 6.5, 2.8)
    fx.desk_lamp(GF, d.world((-2.5, 0.7, 2.85)), r, rot=d.rot)
    fu.office_chair(P("OfficeChair", GF, 18.8, -9.0, F0, 3, r))
    fu.file_cabinet(P("FileCabinet", GF, 22.0, -14.4, F0, 3, r))
    for x in (8.4, 20.0):
        fu.bookshelf(P("Bookshelf", GF, x, -1.25 - 0.65, F0, 0, r), 3.6, 8.4, seed=int(x * 3))
    fu.rug(P("Rug", GF, 11.5, -8.6, F0, 0, r), 7.0, 6.0, "Rug_Grey")
    fu.club_chair(P("ReadingChair", GF, 10.6, -8.6, F0, 1, r))
    fu.side_table(P("SideTable", GF, 13.4, -7.0, F0, 0, r), 0.8, 2.1)
    fx.floor_lamp(GF, (8.0, -6.6, F0), r)
    fu.wall_art(GF, ("x", 6, 1), -6.0, F0 + 6.2, 5.0, 3.0, "Art_Landscape", 0.25, r)
    fu.plant(P("Plant", GF, 22.2, -2.3, F0, 0, r), "snake", 1.0, 12)
    clk = P("Clock", GF, 23.2, -4.0, F0 + 7.5, 3, r)
    fu.clock(clk)
    fx.flush_light(G, (14.5, -8.7, CEIL0), r)


def kitchen():
    r = "Kitchen"
    wx, by = IN_X, IN_Y  # right wall, back wall
    # right run (backs on the garage wall)
    fu.fridge(P("Fridge", GF, wx - 1.35, 1.0, F0, 3, r))
    fu.base_cabinets(P("Cabinets", GF, wx - 1.15, 4.2, F0, 3, r), 2.8)
    fu.range_stove(P("Range", GF, wx - 1.2, 7.1, F0, 3, r))
    fu.base_cabinets(P("Cabinets", GF, wx - 1.15, 12.4, F0, 3, r), 7.6)
    # back run (backs on the back wall): cabinets, farmhouse sink under the window, dishwasher, cabinets
    fu.base_cabinets(P("Cabinets", GF, 11.25, by - 1.15, F0, 0, r), 3.5)
    fu.base_cabinets(P("SinkCabinet", GF, 15.0, by - 1.15, F0, 0, r), 3.6, sink_at=0.0)
    fu.dishwasher(P("Dishwasher", GF, 17.9, by - 1.15, F0, 0, r))
    fu.base_cabinets(P("Cabinets", GF, 19.95, by - 1.15, F0, 0, r), 1.9)
    hz = 3.72
    cm = P("CoffeeMaker", GF, 22.1, by - 0.9, F0 + hz, 0, r)
    fu.coffee_maker(cm)
    fu.knife_block(P("KnifeBlock", GF, 10.4, by - 0.8, F0 + hz, 0, r))
    # uppers, hood, backsplash, under-cabinet lights
    fu.upper_cabinets(P("Uppers", GF, 21.15, by, F0 + 5.3, 0, r), 4.1)
    fu.upper_cabinets(P("Uppers", GF, wx, 1.0, F0 + 7.2, 3, r), 3.4, h=2.3)
    fu.upper_cabinets(P("Uppers", GF, wx, 4.2, F0 + 5.3, 3, r), 2.8)
    fu.hood(P("Hood", GF, wx - 1.15, 7.1, F0, 3, r), 3.4, 6.6, CEIL0 - F0)
    fu.backsplash(P("Backsplash", GF, 16.35, by, F0 + hz, 0, r), 13.7, 0.62)
    fu.backsplash(P("Backsplash", GF, 21.15, by, F0 + hz + 0.62, 0, r), 4.1, 1.0)
    fu.backsplash(P("Backsplash", GF, wx, 6.0, F0 + hz, 3, r), 6.4, 1.6)
    fu.backsplash(P("Backsplash", GF, wx, 7.1, F0 + hz + 1.6, 3, r), 3.0, 1.3)
    fu.backsplash(P("Backsplash", GF, wx, 11.55, F0 + hz, 3, r), 4.7, 0.62)
    fx.strip(G, 19.2, 23.1, by - 1.1, by - 0.9, F0 + 5.27, r)
    fx.strip(G, wx - 1.1, wx - 0.9, 2.85, 5.55, F0 + 5.27, r)
    # island + stools + pendants
    fu.island(P("Island", GF, 13.6, 8.0, F0, 0, r), 7.0, 3.4)
    for x in (11.4, 13.6, 15.8):
        fu.stool(P("Stool", GF, x, 4.9, F0, 0, r))
        fx.pendant(G, (x, 8.2, CEIL0), r, drop=2.2, style="dome", energy=90)
    fu.rug(P("SinkRug", GF, 15.0, 12.6, F0, 0, r), 5.5, 2.0, "Rug_Jute")
    fu.wall_art(GF, ("x", 6, 1), 6.0, F0 + 5.8, 3.0, 3.6, "Art_Warm", 0.25, r)
    for x, y in ((9.6, 2.5), (9.6, 12.0), (18.5, 2.5), (18.0, 11.0)):
        fx.recessed(G, (x, y, CEIL0), r)


def master():
    r = "Master"
    by = -7.0  # bed centred between the two side windows, headboard on the gable wall
    bxc = -IN_X + 4.8
    fu.rug(P("Rug", UF, bxc + 1.0, by, F1, 1, r), 11.0, 9.5, "Rug_Grey")
    fu.bed(UF, bxc, by, F1, 1, 6.6, 8.0, "Duvet_Grey", ("Linen_White", "Fabric_Navy"), "Fabric_Navy", "Knit", r)
    for y in (by - 5.3, by + 5.3):
        fu.nightstand(P("Nightstand", UF, -IN_X + 0.95, y, F1, 1, r))
        fx.table_lamp(UF, (-IN_X + 0.95, y, F1 + 2.3), r, energy=55)
    fu.bench(P("Bench", UF, bxc + 4.0 + 0.85 + 0.9, by, F1, 1, r), 4.0, "Fabric_Cream")
    fu.wall_art(UF, ("x", -24, 1), by, F1 + 7.4, 5.0, 2.4, "Art_Sea", EXT, r)
    fu.wardrobe(P("Wardrobe", UF, -9.0, 3.75 - 1.1, F1, 0, r), 5.0, 8.6)
    dr = P("Dresser", UF, -4.25 - 1.0, -10.2, F1, 3, r)
    fu.dresser(dr, 6.0, 3.6)
    fu.candles(dr, (2.0, 0.0, 3.6))
    fu.tv(P("TV", UF, -4.25, -10.2, F1 + 6.5, 3, r), 5.0)
    fu.club_chair(P("ReadingChair", UF, -8.8, -13.7, F1, 2, r), "Fabric_Cream")
    fx.floor_lamp(UF, (-12.0, -15.0, F1), r)
    fx.ceiling_fan(U, (-13.5, -6.5, CEIL1), r)
    fu.plant(P("Plant", UF, -20.4, -15.0, F1, 0, r), "fiddle", 1.0, 21)


def master_bath():
    r = "MasterBath"
    fu.freestanding_tub(P("Tub", UF, -18.6, 13.9, F1, 0, r))
    fu.rug(P("BathMat", UF, -18.6, 11.0, F1, 0, r), 3.4, 2.0, "Towel_White")
    v = P("Vanity", UF, -12.25 - 1.05, 9.0, F1, 3, r)
    fu.vanity(v, 6.5, sinks=2)
    fu.wall_mirror(UF, ("x", -12, -1), 9.0, F1 + 6.6, 5.6, 3.3, 0.25, r, frame="Chrome")
    fx.vanity_bar(U, (-12.25, 9.0, F1 + 8.9), ("x", -12, -1), r, n=3, span=4.6)
    fu.rug(P("BathMat", UF, -15.6, 9.0, F1, 1, r), 3.0, 1.8, "Towel_Blue")
    fu.toilet(P("Toilet", UF, -IN_X + 1.2, 9.3, F1, 1, r))
    fu.tp_holder(P("TP", UF, -IN_X, 7.6, F1 + 2.4, 1, r))
    fu.towel_bar(P("TowelBar", UF, -15.4, 4.25, F1 + 5.0, 2, r), 2.8, "Towel_White")
    fu.plant(P("Plant", UF, -13.3, 15.3, F1, 0, r), "bushy", 0.7, 33)
    fx.flush_light(U, (-17.7, 10.0, CEIL1), r)


def hall_bath():
    r = "HallBath"
    fu.alcove_tub(P("Tub", UF, -8.0, IN_Y - 1.5, F1, 0, r), 7.5, 3.0, back_h=2.3)
    fu.toilet(P("Toilet", UF, -11.75 + 1.2, 10.4, F1, 1, r))
    fu.tp_holder(P("TP", UF, -11.75, 12.1, F1 + 2.4, 1, r))
    fu.vanity(P("Vanity", UF, -8.0, 4.25 + 1.05, F1, 2, r), 3.6, sinks=1, mat="Cabinet")
    fu.wall_mirror(UF, ("y", 4, 1), -8.0, F1 + 6.4, 2.6, 3.2, 0.25, r, frame="Brass", rounded=True)
    fx.vanity_bar(U, (-8.0, 4.25, F1 + 8.7), ("y", 4, 1), r, n=2, span=2.4)
    fu.towel_bar(P("TowelBar", UF, -4.25, 6.0, F1 + 5.0, 3, r), 2.4, "Towel_Blue")
    fu.rug(P("BathMat", UF, -8.0, 11.9, F1, 0, r), 3.0, 1.8, "Towel_White")
    fx.flush_light(U, (-8.0, 9.0, CEIL1), r, small=True)


def landing():
    r = "Landing"
    fu.rug(P("Runner", UF, -0.8, 2.0, F1, 0, r), 3.0, 14.0, "Rug_Blue")
    fu.bookshelf(P("Bookshelf", UF, -3.1, 4.5, F1, 1, r), 4.0, 7.5, seed=44)
    fu.wall_art(UF, ("x", -4, 1), -9.2, F1 + 5.8, 3.0, 4.0, "Art_Landscape", 0.25, r)
    fu.plant(P("Plant", UF, -2.8, -15.2, F1, 0, r), "snake", 0.9, 45)
    fx.flush_light(U, (-1.0, -11.0, CEIL1), r, small=True)
    fx.flush_light(U, (-1.0, 13.0, CEIL1), r, small=True)


def kids_room():
    r = "KidsRoom"
    fu.rug(P("Rug", UF, 13.5, -9.0, F1, 0, r), 6.5, 6.5, "Rug_Kid", rnd=True)
    fu.bed(UF, 19.6, -1.25 - 4.55, F1, 0, 4.2, 7.5, "Duvet_Kid", ("Linen_White", "Toy_Yellow"), "Fabric_Cream", None, r)
    fu.teddy(P("Teddy", UF, 19.6, -2.9, F1 + 2.4, 0, r), (0, 0, 0), 0.9)
    d = P("Desk", UF, 10.2, -1.25 - 1.3, F1, 0, r)
    fu.desk(d, 5.0, 2.6, 2.6, "Wood_Light")
    fx.desk_lamp(UF, d.world((-1.8, 0.5, 2.6)), r)
    fu.dining_chair(P("Chair", UF, 10.2, -4.5, F1, 2, r), "Wood_Light", "Toy_Red")
    fu.bookshelf(P("Bookshelf", UF, 6.25 + 0.65, -6.6, F1, 1, r), 3.2, 6.0, shelves=4, mat="Wood_Light", seed=77)
    fu.toy_box(P("ToyBox", UF, 14.9, -1.25 - 1.0, F1, 0, r))
    fu.beanbag(P("Beanbag", UF, 12.2, -11.8, F1, 0.5, r), "Fabric_Mustard")
    fu.wall_art(UF, ("y", -1, -1), 19.6, F1 + 7.6, 3.4, 2.0, "Art_Abstract", 0.25, r, frame="Toy_Blue", matte=False)
    fu.wall_art(UF, ("x", 6, 1), -9.0, F1 + 6.6, 1.8, 2.4, "Art_Sea", 0.25, r,
                frame="Wood_Light")
    fx.flush_light(U, (14.7, -8.7, CEIL1), r)


def guest_room():
    r = "GuestRoom"
    gx = 15.6
    fu.rug(P("Rug", UF, gx, 5.5, F1, 0, r), 10.0, 8.5, "Rug_Persian")
    fu.bed(UF, gx, -0.75 + 4.8, F1, 2, 6.0, 8.0, "Duvet_Blue", ("Linen_White", "Fabric_Mustard"), "Fabric_Linen",
           "Knit", r)
    for x in (gx - 5.1, gx + 5.1):
        fu.nightstand(P("Nightstand", UF, x, 0.1, F1, 2, r), 1.9)
        fx.table_lamp(UF, (x, 0.1, F1 + 2.3), r, energy=50)
    fu.bench(P("Bench", UF, gx, 10.3, F1, 2, r), 4.4, "Fabric_Navy")
    dr = P("Dresser", UF, IN_X - 1.0, 13.5, F1, 3, r)
    fu.dresser(dr, 4.6, 3.6)
    fu.vase_flowers(dr, (-1.2, 0.2, 3.6), 0.8)
    fu.wall_mirror(UF, ("x", 24, -1), 13.5, F1 + 6.4, 3.0, 3.6, EXT, r, rounded=True)
    fu.bookshelf(P("Bookshelf", UF, 6.25 + 0.65, 5.0, F1, 1, r), 3.6, 7.5, seed=90)
    fx.floor_lamp(UF, (7.3, 1.0, F1), r)
    fu.wall_art(UF, ("y", -1, 1), gx, F1 + 7.3, 4.6, 2.6, "Art_Landscape", 0.25, r)
    fx.ceiling_fan(U, (gx, 7.5, CEIL1), r, blade_mat="Wood_Light")


CURTAINS = {"Living": "Curtain_Linen", "Dining": "Curtain_Linen", "Office": "Curtain_Linen",
            "Master": "Curtain_Navy", "KidsRoom": "Curtain_Sage", "GuestRoom": "Curtain_Linen"}
SKIP_CURTAINS = {("Dining", "L"), ("GuestRoom", "R"), ("Master", "L")}


def hang_curtains():
    for face, u, sill, w, h, floor, wants in WINDOWS:
        if not wants:
            continue
        axis, plane, sign = face
        pt = (u, plane - sign * 2.0) if axis == "y" else (plane - sign * 2.0, u)
        room = room_at(floor, *pt)
        side = {("y", -1): "F", ("y", 1): "B", ("x", -1): "L", ("x", 1): "R"}[(axis, sign)]
        if room not in CURTAINS or (room, side) in SKIP_CURTAINS or (room, side, u) in SKIP_CURTAINS:
            continue
        layer = GF if floor == 0 else UF
        fu.curtains(layer, face, u, sill, w, h, CURTAINS[room], room, F0 if floor == 0 else F1,
                    CEIL0 if floor == 0 else CEIL1)


def furnish():
    living()
    dining()
    hall()
    office()
    kitchen()
    master()
    master_bath()
    hall_bath()
    landing()
    kids_room()
    guest_room()
    hang_curtains()


_ = (math, IN_Y)
