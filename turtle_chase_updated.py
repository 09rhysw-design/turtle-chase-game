import turtle 
import random 
import json 
import os 
import time 
import re 
import math 
# ========================= 
# Config 
# ========================= 
SCREEN_W, SCREEN_H = 800, 600 
BORDER = 20 
PLAYER_SPEED_BASE = 6.0 
ARROW_SPEED_BASE = 2.0 
FOOD_VALUE = 10 
LEVEL_UP_POINTS = 1
FOOD_COUNT_BASE = 4 
SAVE_FILE = "turtle_chase_save.json" 
# ========================= 
# Prestige requirements 
# ========================= 
# Required best score to prestige from current prestige 'p' to p+1 
PRESTIGE_REQUIREMENTS = { 
 0: 100, # to reach Prestige 1 
 1: 250, # to reach Prestige 2 
 2: 500, # to reach Prestige 3 
 3: 900, # to reach Prestige 4 
 4: 1200, # to reach Prestige 5 
 5: 1600, # to reach Prestige 6 
} 

def prestige_needed_score(current_prestige: int) -> int: 
    """Return the score required to go from 'current_prestige' to the next one.""" 
    if current_prestige in PRESTIGE_REQUIREMENTS: 
        return PRESTIGE_REQUIREMENTS[current_prestige] 
    # Fallback curve after 6: +10k per extra prestige 
    return 20000 + (current_prestige - 5) * 10000 

# ========================= 
# Skins (Player) 
# ========================= 
# Level skins unlock by 'unlock_level' 
# Prestige skins unlock automatically by 'min_prestige' 
SKINS = [ 
    {"name": "Classic Blue", "color": "blue", "unlock_level": 1}, 
    {"name": "Neon Green", "color": "lime", "unlock_level": 2}, 
    {"name": "Sunset Orange", "color": "orange", "unlock_level": 3}, 
    {"name": "Royal Purple", "color": "purple", "unlock_level": 4}, 
    {"name": "Prestige Gold", "color": "#FFD700", "prestige_only": True, "min_prestige": 1}, 
    {"name": "Prestige Emerald", "color": "#2ecc71", "prestige_only": True, "min_prestige": 2}, 
    {"name": "Prestige Sapphire","color": "#3498db", "prestige_only": True, "min_prestige": 3}, 
    {"name": "Prestige Ruby", "color": "#e74c3c", "prestige_only": True, "min_prestige": 4}, 
    {"name": "Prestige Obsidian","color": "#2c3e50", "prestige_only": True, "min_prestige": 5}, 
    {"name": "Prestige Diamond", "color": "#9b59b6", "prestige_only": True, "min_prestige": 6}, 
] 
# ========================= 
# Skins (Arrow) 
# ========================= 
ARROW_SKINS = [ 
    {"name": "Hunter Red", "color": "#e84118", "unlock_level": 1}, 
    {"name": "Stalker Gray", "color": "#7f8c8d", "unlock_level": 2}, 
    {"name": "Void Black", "color": "#2c3e50", "unlock_level": 3}, 
    {"name": "Icy Blue", "color": "#3498db", "unlock_level": 4}, 
    {"name": "Toxic Green", "color": "#2ecc71", "unlock_level": 5}, 
    {"name": "Prestige Crimson", "color": "#c0392b", "prestige_only": True, "min_prestige": 1}, 
    {"name": "Prestige Gold", "color": "#FFD700", "prestige_only": True, "min_prestige": 2}, 
    {"name": "Prestige Amethyst", "color": "#9b59b6", "prestige_only": True, "min_prestige": 3}, 
] 
# ========================= 
# Maps 
# ========================= 
MAPS = [ 
    {"name": "Plain Field", "obstacles": [], "arrow_boost": 0.0}, 
    {"name": "Crossroads", "obstacles": [(-300, 0, 600, 18), (0, -250, 18, 500)], "arrow_boost": 0.1}, 
    {"name": "Maze Lite", "obstacles": [(-300, -50, 600, 20), (-300, 150, 600, 20), 
                                           (-150, -200, 20, 400), (150, -200, 20, 400)], 
     "arrow_boost": 0.2}, 
] 
# ========================= 
# Save system 
# ========================= 

def default_save(): 
    return { 
        "best_score": 0, 
        "prestige": 0, 
        "unlocked_skins": ["Classic Blue"], 
        "selected_skin": "Classic Blue", 
        "selected_map": "Plain Field", 
        "leaderboard": [], 
        "player_name": "Player", # remember last entered name 
        "unlocked_arrow_skins": ["Hunter Red"], 
        "selected_arrow_skin": "Hunter Red", 
    } 

def load_save(): 
    if not os.path.exists(SAVE_FILE): 
        return default_save() 
    try: 
        with open(SAVE_FILE, "r") as f: 
            data = json.load(f) 
        base = default_save() 
        for k in base: 
            if k not in data: 
                data[k] = base[k] 
        return data 
    except Exception: 
        return default_save() 

def save_data(data): 
    try: 
        with open(SAVE_FILE, "w") as f: 
            json.dump(data, f, indent=2) 
    except Exception: 
        pass 
# ========================= 
# Utilities 
# ========================= 

def clamp(x, a, b): 
    return max(a, min(b, x)) 

def rect_collision(ax, ay, aw, ah, bx, by, bw, bh): 
    return (abs(ax - bx) * 2 < aw + bw) and (abs(ay - by) * 2 < ah + bh) 

def point_in_rect(px, py, rx, ry, rw, rh): 
    return (rx - rw/2 <= px <= rx + rw/2) and (ry - rh/2 <= py <= ry + rh/2) 
# ========================= 
# Entity 
# ========================= 

class Entity(turtle.Turtle): 
    def __init__(self, shape="square", color="white", size=1.0): 
        super().__init__(shape=shape, visible=False) 
        self.penup() 
        self.color(color) 
        self.shapesize(stretch_wid=size, stretch_len=size) 
        self.speed(0) 
        self.showturtle() 

# ========================= 
# Game 
# ========================= 

class ChaseGame: 
    def __init__(self): 
        # Screen 
        self.scr = turtle.Screen() 
        self.scr.setup(SCREEN_W, SCREEN_H) 
        self.scr.title("Turtle Chase") 
        self.scr.bgcolor("#101218") 
        self.scr.tracer(0) 

        # Save/state 
        self.save = load_save() 
        self.state = "menu" 
        self.menu_items = [ 
            "Play", 
            "Select skin", 
            "Select arrow skin", 
            "Select map", 
            "Change name", 
            "Prestige", 
            "Leaderboard", 
            "Admin Console", 
            "Quit" 
        ] 
        self.menu_index = 0 

        # UI turtles 
        self.title = turtle.Turtle(visible=False) 
        self.title.penup() 
        self.title.color("#eeeeee") 
        self.title.goto(0, SCREEN_H // 2 - 60) 

        self.menu_texts = [] 

        self.hud = turtle.Turtle(visible=False) 
        self.hud.penup() 
        self.hud.color("#eeeeee") 
        self.hud.goto(-SCREEN_W // 2 + 10, SCREEN_H // 2 - 30) 

        self.msg = turtle.Turtle(visible=False) 
        self.msg.penup() 
        self.msg.color("#dddddd") 

        # Player & arrow 
        self.player = Entity(color=self.skin_color(self.save["selected_skin"]), size=1.2) 
        self.player.goto(0, 0) 
        self.dir_x = 0 
        self.dir_y = 0 
        self.arrow = Entity(shape="triangle", 
                            color=self.arrow_skin_color(self.save["selected_arrow_skin"]), 
                            size=1.2) 
        self.arrow.setheading(0) 

        # Gameplay 
        self.level = 1 
        self.score = 0 
        self.points_to_next = LEVEL_UP_POINTS 
        self.foods = [] 
        self.player_speed = PLAYER_SPEED_BASE 
        self.arrow_speed = ARROW_SPEED_BASE 
        self.selected_map = self.save["selected_map"] 
        self.prestige = self.save["prestige"] 
        self.multiplier = 1 + 0.25 * self.prestige 
        self.obstacles = [] 
        self.obstacle_turtles = [] 
        self.paused = False 

        # Admin flags 
        self.arrow_frozen = False 
        self.god_mode = False 

        # Admin overlay (usable during play) 
        self.admin_overlay_visible = False 
        self.admin_objs = []          # turtles used by the overlay 
        self.admin_feedback = None    # single feedback turtle in admin panel 
        self.overlay_feedback = None  # single feedback turtle in overlay 

        # Indices 
        self.skin_index = [s["name"] for s in SKINS].index(self.save["selected_skin"]) 
        self.arrow_skin_index = [s["name"] for s in ARROW_SKINS].index(self.save["selected_arrow_skin"]) 
        self.map_index = [m["name"] for m in MAPS].index(self.save["selected_map"]) 

        # Menu bindings + first draw 
        self.bind_menu_keys() 
        self.scr.listen() 
        self.draw_menu() 

        # Tick loop 
        self.tick() 

    # ------------------------ 
    # Key bindings 
    # ------------------------ 
    def unbind_all(self): 
        keys = [ 
            "Up", "Down", "Left", "Right", 
            "Return", "space", "Escape", "BackSpace", 
            "w", "a", "s", "d", "1", "0", 
            "F1", "o" 
        ] 
        for key in keys: 
            self.scr.onkey(lambda: None, key) 
        # Disable click handlers too 
        self.scr.onscreenclick(None) 

    def bind_menu_keys(self): 
        self.unbind_all() 
        self.scr.onkey(self.menu_up, "Up") 
        self.scr.onkey(self.menu_down, "Down") 
        self.scr.onkey(self.key_enter, "Return") 
        self.scr.listen() 

    def bind_play_keys(self): 
        self.unbind_all() 
        # Movement start 
        self.scr.onkeypress(lambda: self.set_direction(0, 1), "Up") 
        self.scr.onkeypress(lambda: self.set_direction(0, -1), "Down") 
        self.scr.onkeypress(lambda: self.set_direction(-1, 0), "Left") 
        self.scr.onkeypress(lambda: self.set_direction(1, 0), "Right") 
        self.scr.onkeypress(lambda: self.set_direction(0, 1), "w") 
        self.scr.onkeypress(lambda: self.set_direction(0, -1), "s") 
        self.scr.onkeypress(lambda: self.set_direction(-1, 0), "a") 
        self.scr.onkeypress(lambda: self.set_direction(1, 0), "d") 
        # Movement stop (fallback) 
        self.scr.onkey(lambda: self.set_direction(0, 0), "BackSpace") 
        self.scr.onkey(self.toggle_pause, "space") 
        self.scr.onkey(self.back_to_menu, "Escape") 

        # NEW: toggle admin overlay during play 
        self.scr.onkey(self.toggle_admin_overlay, "F1") 
        self.scr.onkey(self.toggle_admin_overlay, "o")  # fallback 

        self.scr.listen() 

    def bind_skin_keys(self): 
        self.unbind_all() 
        self.scr.onkey(lambda: self.cycle_skin(-1), "Left") 
        self.scr.onkey(lambda: self.cycle_skin(1), "Right") 
        self.scr.onkey(self.key_enter, "Return") 
        self.scr.onkey(self.back_to_menu, "BackSpace") 
        self.scr.listen() 

    def bind_arrow_skin_keys(self): 
        self.unbind_all() 
        self.scr.onkey(lambda: self.cycle_arrow_skin(-1), "Left") 
        self.scr.onkey(lambda: self.cycle_arrow_skin(1), "Right") 
        self.scr.onkey(self.key_enter, "Return") 
        self.scr.onkey(self.back_to_menu, "BackSpace") 
        self.scr.listen() 

    def bind_map_keys(self): 
        self.unbind_all() 
        self.scr.onkey(lambda: self.cycle_map(-1), "Left") 
        self.scr.onkey(lambda: self.cycle_map(1), "Right") 
        self.scr.onkey(self.key_enter, "Return") 
        self.scr.onkey(self.back_to_menu, "BackSpace") 
        self.scr.listen() 

    def bind_dead_keys(self): 
        self.unbind_all() 
        self.scr.onkey(self.restart, "1") 
        self.scr.onkey(self.back_to_menu, "0") 
        self.scr.listen() 

    def bind_admin_keys(self): 
        """Bind clicks and keys for the admin panel.""" 
        self.unbind_all() 
        self.scr.onkey(self.back_to_menu, "BackSpace") 
        self.scr.onscreenclick(self.admin_click, 1) 
        self.scr.listen() 

    # ------------------------ 
    # Menu actions 
    # ------------------------ 
    def menu_up(self): 
        if self.state != "menu": 
            return 
        self.menu_index = (self.menu_index - 1) % len(self.menu_items) 
        self.draw_menu() 

    def menu_down(self): 
        if self.state != "menu": 
            return 
        self.menu_index = (self.menu_index + 1) % len(self.menu_items) 
        self.draw_menu() 

    def key_enter(self): 
        if self.state == "menu": 
            sel = self.menu_items[self.menu_index] 
            if sel == "Play": 
                self.start_game() 
            elif sel == "Select skin": 
                self.state = "skin" 
                self.draw_skin_menu() 
                self.bind_skin_keys() 
            elif sel == "Select arrow skin": 
                self.state = "arrow_skin" 
                self.draw_arrow_skin_menu() 
                self.bind_arrow_skin_keys() 
            elif sel == "Select map": 
                self.state = "map" 
                self.draw_map_menu() 
                self.bind_map_keys() 
            elif sel == "Change name": 
                self.state = "name" 
                self.draw_change_name() 
                self.scr.onkey(self.back_to_menu, "Return") 
                self.scr.onkey(self.back_to_menu, "BackSpace") 
                self.scr.listen() 
            elif sel == "Prestige": 
                self.state = "prestige" 
                self.draw_prestige() 
                self.scr.onkey(self.confirm_prestige, "Return") 
                self.scr.onkey(self.back_to_menu, "BackSpace") 
                self.scr.listen() 
            elif sel == "Leaderboard": 
                self.state = "leaderboard" 
                self.draw_leaderboard() 
                self.scr.onkey(self.back_to_menu, "Return") 
                self.scr.onkey(self.back_to_menu, "BackSpace") 
                self.scr.listen() 
            elif sel == "Admin Console": 
                self.state = "admin_login" 
                self.admin_login() 
            elif sel == "Quit": 
                turtle.bye() 
        elif self.state == "skin": 
            s = SKINS[self.skin_index] 
            if self.is_skin_unlocked(s): 
                self.save["selected_skin"] = s["name"] 
                save_data(self.save) 
                self.player.color(self.skin_color(s["name"])) 
                self.back_to_menu() 
        elif self.state == "arrow_skin": 
            s = ARROW_SKINS[self.arrow_skin_index] 
            if self.is_arrow_skin_unlocked(s): 
                self.save["selected_arrow_skin"] = s["name"] 
                save_data(self.save) 
                self.arrow.color(self.arrow_skin_color(s["name"])) 
                self.back_to_menu() 
        elif self.state == "map": 
            m = MAPS[self.map_index] 
            self.save["selected_map"] = m["name"] 
            save_data(self.save) 
            self.back_to_menu() 

    # ------------------------ 
    # Drawing screens 
    # ------------------------ 
    def clear_texts(self): 
        for t in self.menu_texts: 
            try: 
                t.clear() 
                t.hideturtle() 
            except Exception: 
                pass 
        self.menu_texts = [] 
        self.title.clear() 
        self.title.hideturtle() 
        self.msg.clear() 
        self.msg.hideturtle() 
        # Also clear admin feedback if present 
        self._clear_admin_feedback() 

    def clear_map_objects(self): 
        """Clear foods and obstacles only (keep player/arrow intact for gameplay).""" 
        for f, _, _ in list(self.foods): 
            try: 
                f.hideturtle() 
                f.clear() 
            except Exception: 
                pass 
        self.foods = [] 
        for ot in list(self.obstacle_turtles): 
            try: 
                ot.hideturtle() 
                ot.clear() 
            except Exception: 
                pass 
        self.obstacle_turtles = [] 

    def clear_menu_objects(self): 
        """Hide everything game-related when showing the menu.""" 
        try: 
            self.player.hideturtle() 
        except Exception: 
            pass 
        try: 
            self.arrow.hideturtle() 
        except Exception: 
            pass 
        self.clear_map_objects() 

    def draw_menu(self): 
        self.state = "menu" 
        self.hide_admin_overlay()  # ensure overlay is not visible in menu 
        self.clear_texts() 
        self.clear_menu_objects() 
        self.title.showturtle() 
        self.title.write("TURTLE CHASE", align="center", font=("Arial", 28, "bold")) 
        y = 100 
        for i, item in enumerate(self.menu_items): 
            t = turtle.Turtle(visible=False) 
            t.penup() 
            t.color("#eeeeee") 
            t.goto(0, y - i * 40) 
            prefix = "> " if i == self.menu_index else " " 
            style = "bold" if i == self.menu_index else "normal" 
            t.write(prefix + item, align="center", font=("Arial", 18, style)) 
            self.menu_texts.append(t) 
        ft = turtle.Turtle(visible=False) 
        ft.penup() 
        ft.color("#aaaaaa") 
        ft.goto(0, -SCREEN_H // 2 + 40) 
        ft.write( 
            f"Skin: {self.save['selected_skin']} \\\n" 
            f"Arrow: {self.save.get('selected_arrow_skin', 'Hunter Red')} \\\n" 
            f"Map: {self.save['selected_map']} \\\n" 
            f"Prestige: {self.save['prestige']} \\\n" 
            f"Name: {self.save.get('player_name', 'Player')}", 
            align="center", 
            font=("Arial", 12, "normal") 
        ) 
        self.menu_texts.append(ft) 
        ft2 = turtle.Turtle(visible=False) 
        ft2.penup() 
        ft2.color("#888888") 
        ft2.goto(0, -SCREEN_H // 2 + 20) 
        req = prestige_needed_score(self.prestige) 
        best = self.save.get("best_score", 0) 
        ft2.write( 
            f"Next Prestige target: {best}/{req}", 
            align="center", 
            font=("Arial", 11, "normal") 
        ) 
        self.menu_texts.append(ft2) 

    def draw_skin_menu(self): 
        self.clear_texts() 
        self.clear_menu_objects() 
        self.title.showturtle() 
        self.title.write("SELECT SKIN", align="center", font=("Arial", 26, "bold")) 
        s = SKINS[self.skin_index] 
        t = turtle.Turtle(visible=False) 
        t.penup() 
        t.color("#eeeeee") 
        t.goto(0, 40) 
        status = ( 
            "Unlocked" if self.is_skin_unlocked(s) 
            else (f"Prestige {s.get('min_prestige', 1)}+ required" if s.get("prestige_only", False) 
                  else f"Unlock at level {s.get('unlock_level', 1)}") 
        ) 
        t.write(f"{s['name']} [{status}]", align="center", font=("Arial", 18, "normal")) 
        self.menu_texts.append(t) 
        demo = Entity(color=self.skin_color(s["name"]), size=1.5) 
        demo.goto(0, 0) 
        self.menu_texts.append(demo) 
        i1 = turtle.Turtle(visible=False) 
        i1.penup() 
        i1.color("#aaaaaa") 
        i1.goto(0, -40) 
        i1.write("Left/Right to cycle, Enter to select, Backspace to menu", 
                 align="center", font=("Arial", 12, "normal")) 
        self.menu_texts.append(i1) 

    def draw_arrow_skin_menu(self): 
        self.clear_texts() 
        self.clear_menu_objects() 
        self.title.showturtle() 
        self.title.write("SELECT ARROW SKIN", align="center", font=("Arial", 26, "bold")) 
        s = ARROW_SKINS[self.arrow_skin_index] 
        t = turtle.Turtle(visible=False) 
        t.penup() 
        t.color("#eeeeee") 
        t.goto(0, 40) 
        status = ( 
            "Unlocked" if self.is_arrow_skin_unlocked(s) 
            else (f"Prestige {s.get('min_prestige', 1)}+ required" if s.get("prestige_only", False) 
                  else f"Unlock at level {s.get('unlock_level', 1)}") 
        ) 
        t.write(f"{s['name']} [{status}]", align="center", font=("Arial", 18, "normal")) 
        self.menu_texts.append(t) 
        demo = Entity(shape="triangle", color=self.arrow_skin_color(s["name"]), size=1.5) 
        demo.goto(0, 0) 
        self.menu_texts.append(demo) 
        i1 = turtle.Turtle(visible=False) 
        i1.penup() 
        i1.color("#aaaaaa") 
        i1.goto(0, -40) 
        i1.write("Left/Right to cycle, Enter to select, Backspace to menu", 
                 align="center", font=("Arial", 12, "normal")) 
        self.menu_texts.append(i1) 

    def draw_map_menu(self): 
        self.clear_texts() 
        self.clear_menu_objects() 
        self.title.showturtle() 
        self.title.write("SELECT MAP", align="center", font=("Arial", 26, "bold")) 
        m = MAPS[self.map_index] 
        t = turtle.Turtle(visible=False) 
        t.penup() 
        t.color("#eeeeee") 
        t.goto(0, 40) 
        t.write(f"{m['name']} (arrow boost +{int(m['arrow_boost'] * 100)}%)", 
                align="center", font=("Arial", 18, "normal")) 
        self.menu_texts.append(t) 
        i1 = turtle.Turtle(visible=False) 
        i1.penup() 
        i1.color("#aaaaaa") 
        i1.goto(0, -40) 
        i1.write("Left/Right to cycle, Enter to select, Backspace to menu", 
                 align="center", font=("Arial", 12, "normal")) 
        self.menu_texts.append(i1) 

    def draw_prestige(self): 
        self.clear_texts() 
        self.clear_menu_objects() 
        self.title.showturtle() 
        self.title.write("PRESTIGE", align="center", font=("Arial", 26, "bold")) 
        required = prestige_needed_score(self.prestige) 
        best = self.save.get("best_score", 0) 
        can_prestige = best >= required 
        lines = [ 
            "Prestige resets best score and increases your score multiplier (+25% per prestige).", 
            "", 
            f"Current Prestige: {self.prestige}", 
            f"Required best score for next Prestige: {required}", 
            f"Your best score: {best}", 
            "", 
            ("Press Enter to PRESTIGE" if can_prestige else "Requirement not met"), 
            "Backspace to cancel" 
        ] 
        text = "\n".join(lines) 
        t = turtle.Turtle(visible=False) 
        t.penup() 
        t.color("#eeeeee" if can_prestige else "#aaaaaa") 
        t.goto(0, 40) 
        t.write(text, align="center", font=("Arial", 14, "normal")) 
        self.menu_texts.append(t) 

    def draw_change_name(self): 
        self.clear_texts() 
        self.clear_menu_objects() 
        self.title.showturtle() 
        self.title.write("CHANGE NAME", align="center", font=("Arial", 26, "bold")) 
        current = self.save.get("player_name", "Player") 
        try: 
            name = self.scr.textinput("Change Name", f"Enter your display name (current: {current}):") 
        except Exception: 
            name = None 
        if name is None: 
            name = current 
        name = re.sub(r"[^\w \-]", "", str(name)).strip() 
        if not name: 
            name = current 
        name = name[:16] 
        self.save["player_name"] = name 
        save_data(self.save) 
        t = turtle.Turtle(visible=False) 
        t.penup() 
        t.color("#eeeeee") 
        t.goto(0, 40) 
        t.write(f"Name set to: {name}\nPress Enter/Backspace to return to menu.", 
                align="center", font=("Arial", 14, "normal")) 
        self.menu_texts.append(t) 

    def draw_leaderboard(self): 
        self.clear_texts() 
        self.clear_menu_objects() 
        self.title.showturtle() 
        self.title.write("LEADERBOARD", align="center", font=("Arial", 26, "bold")) 
        entries = list(self.save.get("leaderboard", [])) 
        if not entries: 
            t = turtle.Turtle(visible=False) 
            t.penup() 
            t.color("#eeeeee") 
            t.goto(0, 20) 
            t.write("No scores yet.\nPlay and set a new best score to appear here.", 
                    align="center", font=("Arial", 14, "normal")) 
            self.menu_texts.append(t) 
        else: 
            entries.sort(key=lambda e: e.get("score", 0), reverse=True) 
            hdr = turtle.Turtle(visible=False) 
            hdr.penup() 
            hdr.color("#aaaaaa") 
            hdr.goto(0, 150) 
            hdr.write(f"{'#':>2} {'Name':<12} {'Score':>6} Date", 
                      align="center", font=("Arial", 12, "bold")) 
            self.menu_texts.append(hdr) 
            y_start = 120 
            line_h = 26 
            max_rows = 10 
            for i, e in enumerate(entries[:max_rows]): 
                rank = i + 1 
                name = e.get("name", "Player") 
                score = e.get("score", 0) 
                date = e.get("date", "") 
                row_text = f"{rank:>2}. {name:<12} {score:>6} {date}" 
                row = turtle.Turtle(visible=False) 
                row.penup() 
                row.color("#eeeeee") 
                row.goto(0, y_start - i * line_h) 
                row.write(row_text, align="center", font=("Arial", 14, "normal")) 
                self.menu_texts.append(row) 
            hint = turtle.Turtle(visible=False) 
            hint.penup() 
            hint.color("#aaaaaa") 
            hint.goto(0, -SCREEN_H // 2 + 40) 
            hint.write("Enter / Backspace to return to menu", 
                        align="center", font=("Arial", 12, "normal")) 
            self.menu_texts.append(hint) 

    # ------------------------ 
    # Prestige & helpers 
    # ------------------------ 
    def confirm_prestige(self): 
        required = prestige_needed_score(self.prestige) 
        best = self.save.get("best_score", 0) 
        if best < required: 
            self.msg.clear() 
            self.msg.hideturtle() 
            self.msg.goto(0, -120) 
            self.msg.showturtle() 
            self.msg.color("#ffcc66") 
            self.msg.write( 
                f"Need best score of {required} to prestige.\nKeep pushing!", 
                align="center", 
                font=("Arial", 14, "normal") 
            ) 
            return 
        # Perform prestige 
        self.save["best_score"] = 0 
        self.save["prestige"] = self.save.get("prestige", 0) + 1 
        self.prestige = self.save["prestige"] 
        self.multiplier = 1 + 0.25 * self.prestige 
        save_data(self.save) 
        self.back_to_menu() 

    def skin_color(self, name): 
        for s in SKINS: 
            if s["name"] == name: 
                return s["color"] 
        return "white" 

    def arrow_skin_color(self, name): 
        for s in ARROW_SKINS: 
            if s["name"] == name: 
                return s["color"] 
        return "#e84118" 

    def is_skin_unlocked(self, skin): 
        if skin.get("prestige_only", False): 
            return self.prestige >= skin.get("min_prestige", 1) 
        return (skin["name"] in self.save.get("unlocked_skins", [])) or (self.level >= skin.get("unlock_level", 1)) 

    def is_arrow_skin_unlocked(self, skin): 
        if skin.get("prestige_only", False): 
            return self.prestige >= skin.get("min_prestige", 1) 
        return (skin["name"] in self.save.get("unlocked_arrow_skins", [])) or (self.level >= skin.get("unlock_level", 1)) 

    def cycle_skin(self, d): 
        self.skin_index = (self.skin_index + d) % len(SKINS) 
        self.draw_skin_menu() 

    def cycle_arrow_skin(self, d): 
        self.arrow_skin_index = (self.arrow_skin_index + d) % len(ARROW_SKINS) 
        self.draw_arrow_skin_menu() 

    def cycle_map(self, d): 
        self.map_index = (self.map_index + d) % len(MAPS) 
        self.draw_map_menu() 

    # ------------------------ 
    # Game flow 
    # ------------------------ 
    def start_game(self): 
        self.hide_admin_overlay()  # start fresh 
        self._clear_admin_feedback() 
        self.clear_texts() 
        self.state = "play" 
        self.score = 0 
        self.level = 1 
        self.points_to_next = LEVEL_UP_POINTS 
        self.player_speed = PLAYER_SPEED_BASE 
        self.selected_map = self.save.get("selected_map", "Plain Field") 
        m = next((mm for mm in MAPS if mm["name"] == self.selected_map), MAPS[0]) 
        self.arrow_speed = ARROW_SPEED_BASE + m.get("arrow_boost", 0.0) 
        # Show player/arrow for gameplay 
        self.player.color(self.skin_color(self.save.get("selected_skin", "Classic Blue"))) 
        self.arrow.color(self.arrow_skin_color(self.save.get("selected_arrow_skin", "Hunter Red"))) 
        self.player.showturtle() 
        self.arrow.showturtle() 
        self.dir_x, self.dir_y = 0, 0 
        self.player.goto(0, 0) 
        self.arrow.goto(random.randint(-200, 200), random.randint(-200, 200)) 
        # Clean previous foods/obstacles if any 
        self.clear_map_objects() 
        self.obstacles = m.get("obstacles", []) 
        self.draw_obstacles() 
        self.spawn_foods(FOOD_COUNT_BASE) 
        self.bind_play_keys() 
        self.msg.clear() 
        self.msg.hideturtle() 
        self.scr.listen() 

    def draw_obstacles(self): 
        for (x, y, w, h) in self.obstacles: 
            t = turtle.Turtle(shape="square", visible=False) 
            t.penup() 
            t.color("#3a3f4b") 
            t.goto(x, y) 
            t.shapesize(stretch_len=w / 20.0, stretch_wid=h / 20.0) 
            t.showturtle() 
            self.obstacle_turtles.append(t) 

    def spawn_foods(self, n): 
        for _ in range(n): 
            for _try in range(200): 
                x = random.randint(-SCREEN_W // 2 + BORDER, SCREEN_W // 2 - BORDER) 
                y = random.randint(-SCREEN_H // 2 + BORDER, SCREEN_H // 2 - BORDER) 
                bad = False 
                for (ox, oy, ow, oh) in self.obstacles: 
                    if point_in_rect(x, y, ox, oy, ow, oh): 
                        bad = True 
                        break 
                if bad: 
                    continue 
                px, py = self.player.position() 
                ax, ay = self.arrow.position() 
                if rect_collision(x, y, 20, 20, px, py, 24, 24): 
                    continue 
                if rect_collision(x, y, 20, 20, ax, ay, 24, 24): 
                    continue 
                f = Entity(shape="circle", color="#2ecc71", size=0.8) 
                f.goto(x, y) 
                self.foods.append((f, x, y)) 
                break 

    # ------------------------ 
    # Movement & collisions 
    # ------------------------ 
    def set_direction(self, dx, dy): 
        self.dir_x, self.dir_y = dx, dy 

    def toggle_pause(self): 
        self.paused = not self.paused 
        self.msg.clear() 
        self.msg.hideturtle() 
        if self.paused: 
            self.msg.goto(0, 0) 
            self.msg.showturtle() 
            self.msg.write("PAUSED", align="center", font=("Arial", 24, "bold")) 

    def move_player(self): 
        if self.dir_x == 0 and self.dir_y == 0: 
            return 
        px, py = self.player.position() 
        nx = px + self.dir_x * self.player_speed 
        ny = py + self.dir_y * self.player_speed 
        nx = clamp(nx, -SCREEN_W // 2 + BORDER, SCREEN_W // 2 - BORDER) 
        ny = clamp(ny, -SCREEN_H // 2 + BORDER, SCREEN_H // 2 - BORDER) 
        ox_block = any(rect_collision(nx, py, 24, 24, ox, oy, ow, oh) for (ox, oy, ow, oh) in self.obstacles) 
        oy_block = any(rect_collision(px, ny, 24, 24, ox, oy, ow, oh) for (ox, oy, ow, oh) in self.obstacles) 
        if not ox_block: 
            px = nx 
        if not oy_block: 
            py = ny 
        self.player.goto(px, py) 

    def move_arrow(self): 
        if self.arrow_frozen: 
            return  # Admin: freeze arrow in place 
        ax, ay = self.arrow.position() 
        px, py = self.player.position() 
        vx = px - ax 
        vy = py - ay 
        d = (vx * vx + vy * vy) ** 0.5 
        if d > 1e-3: 
            step = self.arrow_speed 
            ax += (vx / d) * step 
            ay += (vy / d) * step 
            ax = clamp(ax, -SCREEN_W // 2 + BORDER, SCREEN_W // 2 - BORDER) 
            ay = clamp(ay, -SCREEN_H // 2 + BORDER, SCREEN_H // 2 - BORDER) 
            self.arrow.goto(ax, ay) 
            self.arrow.setheading(self.arrow.towards(px, py)) 

    def check_collisions(self): 
        px, py = self.player.position() 
        remaining = [] 
        for (f, fx, fy) in self.foods: 
            if rect_collision(px, py, 24, 24, fx, fy, 20, 20): 
                try: 
                    f.hideturtle() 
                    f.clear() 
                except Exception: 
                    pass 
                add = int(FOOD_VALUE * self.multiplier) 
                self.score += add 
                self.points_to_next -= add 
            else: 
                remaining.append((f, fx, fy)) 
        self.foods = remaining 
        # Auto-replenish food when all are collected 
        if not self.foods and self.state == "play" and not self.paused: 
            self.spawn_foods(FOOD_COUNT_BASE) 
        ax, ay = self.arrow.position() 
        if not self.god_mode and rect_collision(px, py, 24, 24, ax, ay, 24, 24): 
            self.player_dead() 

    def level_up_if_needed(self): 
        if self.points_to_next <= 0: 
            self.level += 1 
            self.points_to_next = LEVEL_UP_POINTS 
            self.player_speed += 0.3 
            self.arrow_speed += 0.25 
            self.spawn_foods(FOOD_COUNT_BASE) 
            # Unlock player skins 
            for s in SKINS: 
                if not s.get("prestige_only", False): 
                    if s["name"] not in self.save["unlocked_skins"]: 
                        if self.level >= s.get("unlock_level", 1): 
                            self.save["unlocked_skins"].append(s["name"]) 
            # Unlock arrow skins 
            for s in ARROW_SKINS: 
                if not s.get("prestige_only", False): 
                    if s["name"] not in self.save["unlocked_arrow_skins"]: 
                        if self.level >= s.get("unlock_level", 1): 
                            self.save["unlocked_arrow_skins"].append(s["name"]) 
            save_data(self.save) 

    def draw_hud(self): 
        self.hud.clear() 
        self.hud.hideturtle() 
        self.hud.showturtle() 
        self.hud.goto(-SCREEN_W // 2 + 10, SCREEN_H // 2 - 30) 
        self.hud.write( 
            f"Score: {self.score} Level: {self.level} Next: {self.points_to_next} Prestige: {self.prestige}", 
            font=("Arial", 12, "normal") 
        ) 
        # Admin state badge 
        if self.god_mode or self.arrow_frozen: 
            badge = [] 
            if self.god_mode: badge.append("GOD") 
            if self.arrow_frozen: badge.append("FREEZE") 
            self.hud.goto(-SCREEN_W // 2 + 10, SCREEN_H // 2 - 48) 
            self.hud.write(f"[ADMIN: {' '.join(badge)}]", font=("Arial", 10, "normal")) 

    def player_dead(self): 
        self.hide_admin_overlay() 
        self._clear_admin_feedback() 
        self.state = "dead" 
        if self.score > self.save.get("best_score", 0): 
            self.save["best_score"] = self.score 
            # Use saved player name 
            name = self.save.get("player_name", "Player") 
            entry = {"name": name, "score": self.score, "date": time.strftime("%Y-%m-%d %H:%M")} 
            self.save.setdefault("leaderboard", []).append(entry) 
            save_data(self.save) 
        self.msg.clear() 
        self.msg.hideturtle() 
        self.msg.goto(0, 0) 
        self.msg.showturtle() 
        self.msg.write( 
            f"You were caught!\nScore: {self.score}\nPress 1 to restart or 0 to return to menu", 
            align="center", 
            font=("Arial", 18, "normal") 
        ) 
        self.bind_dead_keys() 

    # ------------------------ 
    # ADMIN: Login, Panel, Clicks 
    # ------------------------ 
    def admin_login(self): 
        """Prompt for admin password and open the panel if correct.""" 
        self.clear_texts() 
        self.title.showturtle() 
        self.title.write("ADMIN LOGIN", align="center", font=("Arial", 26, "bold")) 
        try: 
            pwd = self.scr.textinput("Admin Access", "Enter password:") 
        except Exception: 
            pwd = None 
        if pwd == "100511": 
            self.state = "admin" 
            self.draw_admin_panel() 
            self.bind_admin_keys() 
        else: 
            t = turtle.Turtle(visible=False) 
            t.penup() 
            t.color("#ff6666") 
            t.goto(0, 40) 
            t.write("Access denied.", align="center", font=("Arial", 11, "normal")) 
            self.menu_texts.append(t) 
            self.scr.onkey(self.back_to_menu, "Return") 
            self.scr.onkey(self.back_to_menu, "BackSpace") 
            self.scr.listen() 
            self.state = "menu" 

    def admin_click(self, x, y): 
        """Handle clicks on admin buttons.""" 
        if self.state != "admin" and not self.admin_overlay_visible: 
            return 
        for btn in getattr(self, "admin_buttons", []): 
            bx, by, bw, bh = btn["x"], btn["y"], btn["w"], btn["h"] 
            if (bx - bw/2) <= x <= (bx + bw/2) and (by - bh/2) <= y <= (by + bh/2): 
                self.admin_execute(btn["action"]) 
                break 

    def draw_admin_panel(self): 
        """Draw the admin panel with clickable buttons.""" 
        self.clear_texts() 
        self._clear_admin_feedback() 
        self.title.showturtle() 
        self.title.write("ADMIN PANEL", align="center", font=("Arial", 10, "bold")) 
        info = turtle.Turtle(visible=False) 
        info.penup() 
        info.color("#aaaaaa") 
        info.goto(0, -SCREEN_H // 2 + 40) 
        info.write("Click a button. Backspace to menu.", 
                   align="center", font=("Arial", 12, "normal")) 
        self.menu_texts.append(info) 
        # Define buttons 
        buttons = [ 
            ("Add 5000 Score", "add_score_5000"), 
            ("Set Level 10", "set_level_10"), 
            ("Unlock All Skins", "unlock_skins"), 
            ("Unlock All Arrow Skins", "unlock_arrow_skins"), 
            ("Prestige +1", "prestige_plus_one"), 
            ("Spawn 20 Foods", "spawn_20"), 
            ("Teleport Center", "teleport_center"), 
            ("Freeze/Unfreeze Arrow", "toggle_freeze_arrow"), 
            ("Toggle GOD MODE", "toggle_god_mode"), 
            ("Reset Save", "reset_save"), 
            ("Set Player Speed", "set_player_speed"), 
            ("Set Arrow Speed", "set_arrow_speed"), 
        ] 
        # Grid layout 
        cols = 3 
        bw, bh = 220, 40 
        x_start = - (cols - 1) * (bw + 20) / 2 
        y_start = 120 

        self.admin_buttons = [] 
        for i, (label, action) in enumerate(buttons): 
            col = i % cols 
            row = i // cols 
            x = x_start + col * (bw + 20) 
            y = y_start - row * (bh + 16) 
            label_text = f"{label} [{action}]" 
            self._draw_button(x, y, bw, bh, label_text) 
            self.admin_buttons.append({"x": x, "y": y, "w": bw, "h": bh, "label": label_text, "action": action}) 

    def _draw_button(self, x, y, w, h, label): 
        """Draw a button rectangle with text.""" 
        rect = turtle.Turtle(visible=False) 
        rect.shape("square") 
        rect.color("#34495e") 
        rect.penup() 
        rect.goto(x, y) 
        rect.shapesize(stretch_len=w / 20.0, stretch_wid=h / 20.0) 
        rect.showturtle() 
        self.menu_texts.append(rect) 
        txt = turtle.Turtle(visible=False) 
        txt.penup() 
        txt.color("#ecf0f1") 
        txt.goto(x, y - 8) 
        txt.write(label, align="center", font=("Arial", 12, "bold")) 
        self.menu_texts.append(txt) 

    def admin_execute(self, action): 
        """Run the selected admin action and give user feedback.""" 
        msg = "" 
        if action == "add_score_5000": 
            add = int(5000 * self.multiplier) 
            self.score += add 
            self.points_to_next -= add 
            msg = f"+{add} score added." 
        elif action == "set_level_10": 
            self.level = 10 
            self.points_to_next = LEVEL_UP_POINTS 
            self.player_speed = PLAYER_SPEED_BASE + 0.3 * (self.level - 1) 
            self.arrow_speed = ARROW_SPEED_BASE + 0.25 * (self.level - 1) 
            msg = "Level set to 10." 
        elif action == "unlock_skins": 
            for s in SKINS: 
                name = s["name"] 
                if name not in self.save["unlocked_skins"]: 
                    self.save["unlocked_skins"].append(name) 
            save_data(self.save) 
            msg = "All player skins unlocked." 
        elif action == "unlock_arrow_skins": 
            for s in ARROW_SKINS: 
                name = s["name"] 
                if name not in self.save["unlocked_arrow_skins"]: 
                    self.save["unlocked_arrow_skins"].append(name) 
            save_data(self.save) 
            msg = "All arrow skins unlocked." 
        elif action == "prestige_plus_one": 
            self.save["prestige"] = self.save.get("prestige", 0) + 1 
            self.prestige = self.save["prestige"] 
            self.multiplier = 1 + 0.25 * self.prestige 
            save_data(self.save) 
            msg = f"Prestige increased to {self.prestige}." 
        elif action == "spawn_20": 
            self.spawn_foods(20) 
            msg = "Spawned 20 foods." 
        elif action == "teleport_center": 
            self.player.goto(0, 0) 
            msg = "Teleported player to center." 
        elif action == "toggle_freeze_arrow": 
            self.arrow_frozen = not self.arrow_frozen 
            msg = "Arrow frozen." if self.arrow_frozen else "Arrow unfrozen." 
        elif action == "toggle_god_mode": 
            self.god_mode = not self.god_mode 
            msg = "GOD MODE ON (no arrow deaths)." if self.god_mode else "GOD MODE OFF." 
        elif action == "reset_save": 
            self.save = default_save() 
            save_data(self.save) 
            self.prestige = self.save["prestige"] 
            self.multiplier = 1 + 0.25 * self.prestige 
            msg = "Save reset to defaults." 
        elif action == "set_player_speed": 
            try: 
                s = self.scr.textinput("Player Speed", f"Current: {self.player_speed}\nEnter new speed:") 
                if s: 
                    self.player_speed = float(s) 
                    msg = f"Player speed set to {self.player_speed}." 
                else:
                    msg = "Player speed unchanged." 
            except Exception: 
                msg = "Invalid player speed." 
        elif action == "set_arrow_speed": 
            try: 
                s = self.scr.textinput("Arrow Speed", f"Current: {self.arrow_speed}\nEnter new speed:") 
                if s: 
                    self.arrow_speed = float(s) 
                    msg = f"Arrow speed set to {self.arrow_speed}." 
                else:
                    msg = "Arrow speed unchanged." 
            except Exception: 
                msg = "Invalid arrow speed." 
        else: 
            msg = "Unknown action." 

        # Feedback (replace existing and auto-hide) 
        if self.admin_overlay_visible:
            self._overlay_feedback(msg)
        else:
            self._panel_feedback(msg)

    # ------------------------ 
    # Admin overlay & feedback helpers 
    # ------------------------ 
    def _draw_button_to_list(self, target_list, x, y, w, h, label): 
        """Draw a button rectangle with text and push turtles to target_list.""" 
        rect = turtle.Turtle(visible=False) 
        rect.shape("square") 
        rect.color("#34495e") 
        rect.penup() 
        rect.goto(x, y) 
        rect.shapesize(stretch_len=w / 20.0, stretch_wid=h / 20.0) 
        rect.showturtle() 
        target_list.append(rect) 

        txt = turtle.Turtle(visible=False) 
        txt.penup() 
        txt.color("#ecf0f1") 
        txt.goto(x, y - 8) 
        txt.write(label, align="center", font=("Arial", 12, "bold")) 
        target_list.append(txt) 

    def draw_admin_overlay(self): 
        """Draw a compact admin overlay usable during the game.""" 
        self.hide_admin_overlay() 
        # Title (small, top-right) 
        title = turtle.Turtle(visible=False) 
        title.penup() 
        title.color("#ecf0f1") 
        title.goto(SCREEN_W//2 - 220, SCREEN_H//2 - 40)  # near top-right 
        title.write("ADMIN (F1/o to close)", align="center", font=("Arial", 12, "bold")) 
        title.showturtle() 
        self.admin_objs.append(title) 

        # Buttons: reuse same set as the admin panel 
        buttons = [ 
            ("Add 5000 Score", "add_score_5000"), 
            ("Set Level 10", "set_level_10"), 
            ("Unlock All Skins", "unlock_skins"), 
            ("Unlock All Arrow Skins", "unlock_arrow_skins"), 
            ("Prestige +1", "prestige_plus_one"), 
            ("Spawn 20 Foods", "spawn_20"), 
            ("Teleport Center", "teleport_center"), 
            ("Freeze/Unfreeze Arrow", "toggle_freeze_arrow"), 
            ("Toggle GOD MODE", "toggle_god_mode"), 
            ("Reset Save", "reset_save"), 
            ("Set Player Speed", "set_player_speed"), 
            ("Set Arrow Speed", "set_arrow_speed"), 
        ] 

        # Compact top-right grid (2 columns) 
        cols = 2 
        bw, bh = 200, 32 
        x_start = SCREEN_W//2 - (bw + 16)  # shift from right edge 
        y_start = SCREEN_H//2 - 80 

        self.admin_buttons = []  # share the same list for click detection 

        for i, (label, action) in enumerate(buttons): 
            col = i % cols 
            row = i // cols 
            x = x_start - col * (bw + 20)   # move left for columns 
            y = y_start - row * (bh + 12) 
            label_text = f"{label} [{action}]" 
            self._draw_button_to_list(self.admin_objs, x, y, bw, bh, label_text) 
            self.admin_buttons.append({"x": x, "y": y, "w": bw, "h": bh, "label": label_text, "action": action}) 

    def hide_admin_overlay(self): 
        """Clear overlay objects and feedback.""" 
        for t in list(self.admin_objs): 
            try: 
                t.hideturtle() 
                t.clear() 
            except Exception: 
                pass 
        self.admin_objs = [] 
        if self.overlay_feedback: 
            try:
                self.overlay_feedback.hideturtle()
                self.overlay_feedback.clear()
            except Exception:
                pass
            self.overlay_feedback = None
        self.admin_overlay_visible = False 

    def toggle_admin_overlay(self): 
        """Toggle overlay while keeping the game running.""" 
        self.admin_overlay_visible = not self.admin_overlay_visible 
        if self.admin_overlay_visible: 
            # Allow clicking buttons while playing 
            self.scr.onscreenclick(self.admin_click, 1) 
            self.draw_admin_overlay() 
        else: 
            # Stop listening for clicks and clear overlay 
            self.scr.onscreenclick(None) 
            self.hide_admin_overlay() 

    def _overlay_feedback(self, msg): 
        """Small feedback line near overlay title. Replaces previous and auto-hides.""" 
        # Clear previous overlay feedback 
        if self.overlay_feedback:
            try:
                self.overlay_feedback.clear()
                self.overlay_feedback.hideturtle()
            except Exception:
                pass
            self.overlay_feedback = None
        fb = turtle.Turtle(visible=False) 
        fb.penup() 
        fb.color("#ffcc66") 
        fb.goto(SCREEN_W//2 - 220, SCREEN_H//2 - 60) 
        fb.write(msg, align="center", font=("Arial", 10, "normal")) 
        fb.showturtle() 
        self.overlay_feedback = fb 
        # Auto-hide after 2 seconds 
        def _clear_fb(): 
            if self.overlay_feedback:
                try:
                    self.overlay_feedback.clear()
                    self.overlay_feedback.hideturtle()
                except Exception:
                    pass
                self.overlay_feedback = None
        self.scr.ontimer(_clear_fb, 2000) 

    def _panel_feedback(self, msg): 
        """Feedback in admin panel (menu). Replaces previous and auto-hides.""" 
        self._clear_admin_feedback() 
        fb = turtle.Turtle(visible=False) 
        fb.penup() 
        fb.color("#ffcc66") 
        fb.goto(0, -SCREEN_H // 2 + 20) 
        fb.write(msg, align="center", font=("Arial", 12, "normal")) 
        fb.showturtle() 
        self.admin_feedback = fb 
        # Auto-hide after 3 seconds 
        def _clear_fb(): 
            self._clear_admin_feedback() 
        self.scr.ontimer(_clear_fb, 3000) 

    def _clear_admin_feedback(self): 
        if self.admin_feedback: 
            try: 
                self.admin_feedback.clear() 
                self.admin_feedback.hideturtle() 
            except Exception:
                pass 
            self.admin_feedback = None 

    # ------------------------ 
    # Restart / Menu / Tick 
    # ------------------------ 
    def restart(self): 
        self.start_game() 

    def back_to_menu(self): 
        self.hide_admin_overlay()
        self._clear_admin_feedback() 
        self.clear_menu_objects() 
        self.bind_menu_keys() 
        self.draw_menu() 
        self.state = "menu" 

    def tick(self): 
        try: 
            if self.state == "play" and not self.paused: 
                self.move_player() 
                self.move_arrow() 
                self.check_collisions() 
                self.level_up_if_needed() 
                self.draw_hud() 
                self.scr.update() 
        except turtle.Terminator: 
            return 
        self.scr.ontimer(self.tick, 16)  # ~60 FPS 

# ========================= 
# Entry 
# ========================= 
if __name__ == "__main__": 
    ChaseGame() 
    turtle.mainloop() 
