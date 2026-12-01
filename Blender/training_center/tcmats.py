"""Training-center materials, added to the house material catalogue (metre scale)."""

from house import mats as M


def _p(rgb, rough=0.7):
    return (M.k_paint, {"rgb": rgb, "rough": rough}, "SmoothPlastic")


def _s(rgb, rough=0.35):
    return (M.k_satin, {"rgb": rgb, "rough": rough}, "SmoothPlastic")


NEW = {
    # finishes
    "Terrazzo": (M.k_concrete, {"rgb": (0.42, 0.42, 0.41), "joints": (6.0, 6.0)}, "Marble"),
    "Panel_White": (M.k_tile, {"rgb": (0.7, 0.71, 0.7), "grout": (0.7, 0.7, 0.69), "w": 1.2, "h": 3.0,
                               "plane": "UZ", "gloss": 0.35, "vary": 0.02}, "SmoothPlastic"),
    "Panel_Dark": (M.k_tile, {"rgb": (0.12, 0.13, 0.15), "grout": (0.05, 0.05, 0.06), "w": 1.2, "h": 3.0,
                              "plane": "UZ", "gloss": 0.4, "vary": 0.02}, "SmoothPlastic"),
    "Ceiling_Tile": (M.k_tile, {"rgb": (0.86, 0.86, 0.85), "grout": (0.6, 0.6, 0.6), "w": 0.6, "h": 0.6,
                                "gloss": 0.8, "vary": 0.01}, "SmoothPlastic"),
    "Metal_Deck": (M.k_metal, {"rgb": (0.5, 0.52, 0.54), "rough": 0.55, "metallic": 0.6}, "Metal"),
    "Epoxy_Grey": (M.k_concrete, {"rgb": (0.42, 0.44, 0.45)}, "SmoothPlastic"),
    "Epoxy_Blue": (M.k_concrete, {"rgb": (0.16, 0.25, 0.38)}, "SmoothPlastic"),
    "Epoxy_Black": (M.k_plastic, {"rgb": (0.02, 0.02, 0.022), "rough": 0.08, "coat": 0.8}, "SmoothPlastic"),
    "Tile_Floor_M": (M.k_tile, {"rgb": (0.6, 0.6, 0.58), "grout": (0.4, 0.4, 0.38), "w": 0.6, "h": 0.6}, "CeramicTiles"),
    "Carpet_Tile": (M.k_carpet, {"rgb": (0.2, 0.22, 0.26), "scale": 400.0}, "Carpet"),
    "Rubber_Floor": (M.k_concrete, {"rgb": (0.08, 0.08, 0.085)}, "Rubber"),
    "Regolith": (M.k_concrete, {"rgb": (0.26, 0.25, 0.23)}, "Sand"),
    "Panel_Accent": _s((0.12, 0.2, 0.32), 0.4),
    "Raised_Floor": (M.k_tile, {"rgb": (0.7, 0.7, 0.7), "grout": (0.3, 0.3, 0.3), "w": 0.6, "h": 0.6}, "DiamondPlate"),
    "Vinyl_Med": (M.k_tile, {"rgb": (0.72, 0.76, 0.74), "grout": (0.6, 0.64, 0.62), "w": 1.2, "h": 1.2, "gloss": 0.2},
                  "SmoothPlastic"),
    "Cladding": (M.k_tile, {"rgb": (0.6, 0.62, 0.64), "grout": (0.35, 0.36, 0.38), "w": 1.0, "h": 6.0, "plane": "UZ",
                            "gloss": 0.35, "vary": 0.03}, "Metal"),
    "Roof_Membrane": (M.k_concrete, {"rgb": (0.72, 0.72, 0.7)}, "Concrete"),
    "Skirting": _s((0.15, 0.15, 0.16)),
    "Light_Panel": (M.k_emit, {"rgb": (1.0, 0.97, 0.92), "strength": 12.0}, "Neon"),
    # metals and structure
    "Steel_Frame": (M.k_metal, {"rgb": (0.35, 0.37, 0.4), "rough": 0.4, "metallic": 0.8}, "Metal"),
    "Steel_Dark": (M.k_metal, {"rgb": (0.1, 0.11, 0.12), "rough": 0.45, "metallic": 0.6}, "Metal"),
    "Steel_Rail": (M.k_metal, {"rgb": (0.75, 0.75, 0.77), "rough": 0.25, "brushed": True}, "Metal"),
    "Grating": (M.k_metal, {"rgb": (0.4, 0.4, 0.42), "rough": 0.6, "metallic": 0.7}, "DiamondPlate"),
    "Crane_Yellow": _s((0.85, 0.6, 0.05), 0.4),
    "Safety_Yellow": _s((0.9, 0.7, 0.05), 0.5),
    "Centrifuge_Blue": _s((0.08, 0.2, 0.45), 0.35),
    "Rollup": (M.k_tile, {"rgb": (0.55, 0.57, 0.6), "grout": (0.3, 0.3, 0.32), "w": 50.0, "h": 0.15, "plane": "UZ"},
               "Metal"),
    "Chamber_Grey": _s((0.55, 0.57, 0.6), 0.4),
    "Machine_Green": _s((0.25, 0.4, 0.3), 0.4),
    "Gold_Foil": (M.k_metal, {"rgb": (0.8, 0.6, 0.2), "rough": 0.25, "brushed": True}, "Foil"),
    "Solar_Panel": (M.k_tile, {"rgb": (0.05, 0.08, 0.2), "grout": (0.6, 0.6, 0.6), "w": 0.5, "h": 0.5, "gloss": 0.05},
                    "Glass"),
    "Heat_Shield": _p((0.22, 0.17, 0.12), 0.9),
    # spacecraft / gear
    "Module_White": _s((0.82, 0.82, 0.8), 0.45),
    "Suit_White": (M.k_fabric, {"rgb": (0.85, 0.84, 0.8), "scale": 300.0}, "Fabric"),
    "Suit_Grey": _s((0.4, 0.42, 0.45), 0.5),
    "Visor": (M.k_metal, {"rgb": (0.75, 0.55, 0.2), "rough": 0.05}, "Glass"),
    "Sim_Shell": _s((0.75, 0.76, 0.78), 0.3),
    "Scuba_Yellow": _s((0.95, 0.75, 0.05), 0.3),
    "Raft_Orange": _s((0.95, 0.35, 0.05), 0.5),
    "Rock": (M.k_concrete, {"rgb": (0.3, 0.29, 0.27)}, "Rock"),
    # water
    "Tile_Pool": (M.k_tile, {"rgb": (0.55, 0.75, 0.82), "grout": (0.8, 0.85, 0.86), "w": 0.25, "h": 0.25}, "CeramicTiles"),
    "Tile_Dark": _s((0.05, 0.1, 0.2), 0.2),
    "Pool_Water": (M.k_glass, {"rgb": (0.35, 0.62, 0.8), "rough": 0.02, "ior": 1.08}, "Glass"),
    "Concrete_Light": (M.k_concrete, {"rgb": (0.62, 0.62, 0.6)}, "Concrete"),
    # furnishings
    "Desk_Top": _s((0.82, 0.8, 0.76), 0.3),
    "Desk_Body": _s((0.25, 0.26, 0.28), 0.4),
    "Desk_Front": (M.k_wood, {"light": (0.55, 0.38, 0.22), "dark": (0.35, 0.22, 0.12), "coat": 0.4}, "Wood"),
    "Screen_On": (M.k_emit, {"rgb": (0.25, 0.5, 0.9), "strength": 3.0}, "Neon"),
    "Screen_Map": (M.k_emit, {"rgb": (0.15, 0.7, 0.55), "strength": 3.0}, "Neon"),
    "LED_Green": (M.k_emit, {"rgb": (0.2, 1.0, 0.3), "strength": 20.0}, "Neon"),
    "Whiteboard": _s((0.95, 0.95, 0.95), 0.1),
    "Wood_Stage": (M.k_wood, {"light": (0.35, 0.22, 0.12), "dark": (0.2, 0.12, 0.06), "planks": (2.0, 0.15)}, "WoodPlanks"),
    "Wood_Bench": (M.k_wood, {"light": (0.6, 0.45, 0.28), "dark": (0.4, 0.28, 0.15)}, "Wood"),
    "Seat_Red": (M.k_fabric, {"rgb": (0.45, 0.06, 0.06), "scale": 400.0}, "Fabric"),
    "Rack_Black": _s((0.03, 0.03, 0.035), 0.4),
    "Locker_Blue": _s((0.12, 0.25, 0.45), 0.35),
    "Pegboard": _p((0.55, 0.45, 0.3), 0.8),
    "Rubber_Mat": _p((0.05, 0.05, 0.05), 0.95),
    "Vinyl_Pad": _s((0.1, 0.25, 0.35), 0.4),
    "Mirror_Wall": (M.k_mirror, {}, "Glass"),
    "Bedding_White": (M.k_fabric, {"rgb": (0.9, 0.9, 0.88), "scale": 400.0}, "Fabric"),
    "Curtain_Blue": (M.k_fabric, {"rgb": (0.35, 0.55, 0.65), "scale": 300.0}, "Fabric"),
    "Cabinet_Med": _s((0.85, 0.86, 0.85), 0.3),
    "Crate": (M.k_wood, {"light": (0.65, 0.5, 0.3), "dark": (0.45, 0.33, 0.18)}, "WoodPlanks"),
    "Feature_Wall": _p((0.05, 0.08, 0.16), 0.6),
    "Patch_Blue": _s((0.1, 0.25, 0.6), 0.3),
    "Patch_Red": _s((0.6, 0.08, 0.06), 0.3),
    "Patch_Gold": (M.k_metal, {"rgb": (0.8, 0.62, 0.25), "rough": 0.25}, "Metal"),
    "Roof_Metal": (M.k_tile, {"rgb": (0.62, 0.64, 0.67), "grout": (0.42, 0.44, 0.47), "w": 0.5, "h": 200.0,
                              "plane": "XZ", "gloss": 0.3, "vary": 0.02}, "Metal"),
    "Steel_White": (M.k_metal, {"rgb": (0.88, 0.89, 0.9), "rough": 0.3, "metallic": 0.4}, "Metal"),
    "Sign_Text": (M.k_emit, {"rgb": (0.95, 0.95, 1.0), "strength": 2.0}, "Neon"),
    "Sign_Plate": _s((0.06, 0.08, 0.14), 0.3),
}
M.SPEC.update(NEW)
