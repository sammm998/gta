"""Hämtar CC0-modeller från Poly Haven (glTF 1k) till data/raw/models. Namn som inte finns hoppas över."""
import json, os, urllib.request, concurrent.futures as cf
OUT = os.path.join(os.path.dirname(__file__), '../../data/raw/models'); B = 'https://dl.polyhaven.org/file/ph-assets/Models'
N = '''jacaranda_tree island_tree_01 island_tree_02 island_tree_03 searsia_lucida searsia_burchellii quiver_tree_01 quiver_tree_02 shrub_01 shrub_02 shrub_03 shrub_04 shrub_sorrel_01 tree_small_02 pachira_aquatica_01 dead_quiver_trunk dead_tree_trunk
didelta_spinosa wild_rooibos_bush grass_medium_01 grass_medium_02 grass_bermuda_01 weed_plant_02 nettle_plant dandelion_01 dry_branches_medium_01 fern_02 flower_gazania calathea_orbifolia_01 anthurium_botany_01
namaqualand_boulder_02 namaqualand_boulder_03 namaqualand_boulder_04 namaqualand_boulder_05 namaqualand_boulder_06 namaqualand_rocks_01 namaqualand_rocks_02 namaqualand_cliff_01 namaqualand_cliff_02 boulder_01 rock_07 rock_09 coast_land_rocks_01 coast_land_rocks_02
fire_hydrant street_lamp_01 street_lamp_02 concrete_road_barrier concrete_road_barrier_02 utility_box_01 utility_box_02 power_box_01 metal_trash_can wooden_picnic_table modular_electricity_poles modular_street_seating modular_chainlink_fence modular_fire_escape modular_airduct_rectangular_01 modular_airduct_circular_01 security_camera_01 security_light covered_car WetFloorSign_01 korean_public_payphone_01 outdoor_table_chair_set_01 plastic_monobloc_chair_01 cardboard_box_01 old_tyre propane_tank planter_box_01 planter_box_02 planter_pot_clay rollershutter_door large_iron_gate trash_bag garbage_bag street_rat water_manhole_cover manhole_cover traffic_cone wheelie_bin_01
potted_plant_01 potted_plant_02 potted_plant_04 Sofa_01 sofa_02 sofa_03 modern_arm_chair_01 ArmChair_01 green_chair_01 mid_century_lounge_chair Ottoman_01 Chandelier_01 Chandelier_02 Chandelier_03 modern_ceiling_lamp_01 Television_01 GothicBed_01 coffee_table_round_01 modern_coffee_table_01 modern_coffee_table_02 CoffeeTable_01 side_table_01 side_table_tall_01 desk_lamp_arm_01 bar_chair_round_01 dining_chair_02 dining_table round_wooden_table_01 round_wooden_table_02 ClassicNightstand_01 ClassicConsole_01 modern_wooden_cabinet drawer_cabinet vintage_wooden_drawer_01 chinese_console_table fancy_picture_frame_01 fancy_picture_frame_02 hanging_picture_frame_01 hanging_picture_frame_02 hanging_picture_frame_03 ornate_mirror_01 mantel_clock_01 alarm_clock_01 throw_pillows_01 metal_office_desk SchoolChair_01 steel_frame_shelves_01 steel_frame_shelves_02 steel_frame_shelves_03 wooden_display_shelves_01 Shelf_01 painted_wooden_bench
marble_bust_01 lion_head horse_statue_01 concrete_cat_statue brass_vase_01 brass_vase_02 ceramic_vase_01 ceramic_vase_02 ceramic_vase_03 treasure_chest wine_barrel_01 CashRegister_01 CoffeeCart_01 classic_laptop Camera_01 vintage_video_camera boombox cassette_player Ukulele_01 rubber_duck_toy garden_gnome baseball_01 dartboard chess_set vintage_telephone_wall_clock retro_multimeter electric_fan
croissant food_apple_01 food_pears_asian_01 food_lime_01 food_kiwi_01 food_avocado_01 food_pomegranate_01 carrot_cake strawberry_chocolate_cake russian_food_cans_01 wine_bottles_01 bleach_bottle tea_set_01 jug_01 wooden_bowl_01 book_encyclopedia_set_01 service_pistol ornate_war_hammer antique_estoc folding_wooden_stool metal_stool_01 metal_stool_02 wooden_stool_02 ceiling_fan hanging_industrial_lamp industrial_wall_lamp mounted_fluorescent_lights lightbulb_01 cheese_board_01 lemon food_lemon_01 bananas food_banana_01'''.split()
def get(u):
    r = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}); return urllib.request.urlopen(r, timeout=60).read()
def one(n):
    d = f'{OUT}/{n}'; f = f'{d}/{n}.gltf'
    if os.path.exists(f + '.ok'): return n, 'finns'
    try: g = get(f'{B}/gltf/1k/{n}/{n}_1k.gltf')
    except Exception as e: return n, 'saknas'
    os.makedirs(d, exist_ok=True); j = json.loads(g)
    try:
        for b in j['buffers']: open(f'{d}/{os.path.basename(b["uri"])}', 'wb').write(get(f'{B}/gltf/4k/{n}/{b["uri"]}') if False else get(f'{B}/gltf/1k/{n}/{b["uri"]}'))
        for i in j.get('images', []):
            t = os.path.basename(i['uri'])
            try: q = get(f'{B}/jpg/1k/{n}/{t}')
            except Exception: q = get(f'{B}/gltf/1k/{n}/{i["uri"]}')
            os.makedirs(f'{d}/textures', exist_ok=True); open(f'{d}/textures/{t}', 'wb').write(q)
    except Exception as e: return n, f'FEL {e}'
    open(f, 'wb').write(g); open(f + '.ok', 'w').write('1'); return n, sum(a['count'] for a in (j['accessors'][p['indices']] for m in j['meshes'] for p in m['primitives'])) // 3
with cf.ThreadPoolExecutor(6) as ex:
    for n, r in ex.map(one, N): print(n, r, flush=True)

def alpha(n):
    f = f'{OUT}/{n}/{n}.gltf'
    if not os.path.exists(f): return
    g = json.load(open(f)); o = []
    for m in g['materials']:
        if m.get('alphaMode') and 'glass' not in m['name'].lower():
            t = m.get('pbrMetallicRoughness', {}).get('baseColorTexture')
            if not t: continue
            u = os.path.basename(g['images'][g['textures'][t['index']]['source']]['uri']); a = u.replace('_diff_', '_alpha_').replace('_col_', '_alpha_').replace('.jpg', '.png'); q = f'{OUT}/{n}/textures/{a}'
            if os.path.exists(q) or a == u: continue
            try: open(q, 'wb').write(get(f'{B}/png/1k/{n}/{a}')); o.append(a)
            except Exception as e: o.append(f'{a} {e}')
    return n, o
with cf.ThreadPoolExecutor(6) as ex:
    for r in ex.map(alpha, N):
        if r and r[1]: print('alfa', *r)
