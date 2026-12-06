"""
TARGET SHOOTER  -  built with Ursina
Run:  pip install ursina   then   python target_shooter.py

Controls
  WASD move | SPACE jump | SHIFT sprint | CTRL (or C) crouch
  Mouse aim | LEFT CLICK shoot | R reload | P pause
"""
from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
from random import uniform, choice, random
from math import sin, sqrt, atan2, degrees
import os


def rgb(r, g, b, a=255):
    return color.Color(r / 255, g / 255, b / 255, a / 255)

app = Ursina()
window.title = "Target Shooter"
window.color = rgb(100, 150, 190)
window.exit_button.visible = False
window.fps_counter.enabled = False
camera.fov = 90

SPAWN = Vec3(0, 2, -43)
MAG_SIZE = 15
RELOAD_TIME = 1.3
FIRE_DELAY = 0.2
HS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'highscore.txt')

LEVELS = [
    dict(name='Rookie',   time=90, goal=120, targets=5, speed=1.6, value=10, size=1.25,
         fire_rate=0,   damage=0, accuracy=0,   golden=0.10),
    dict(name='Marksman', time=80, goal=220, targets=7, speed=3.4, value=15, size=1.05,
         fire_rate=3.5, damage=7, accuracy=.55, golden=0.15),
    dict(name='Sniper',   time=75, goal=380, targets=9, speed=5.2, value=20, size=0.90,
         fire_rate=2.2, damage=9, accuracy=.65, golden=0.18),
]
# GAME STATE
state = 'menu'          
current_level = 0
cfg = LEVELS[0]
banked_score = 0        
level_score = 0
time_left = 0.0
health = 100
ammo = MAG_SIZE
reloading = False
last_shot = 0.0
crouching = False
shots_fired = 0
shots_hit = 0
targets = []
OBSTACLES = []         
banner_token = 0
high_score = 0

try:
    with open(HS_FILE) as f:
        high_score = int(f.read().strip())
except Exception:
    high_score = 0


def save_high_score(score):
    global high_score
    if score > high_score:
        high_score = score
        try:
            with open(HS_FILE, 'w') as f:
                f.write(str(high_score))
        except Exception:
            pass


# interface
Sky()

ground = Entity(model='plane', texture='grass', texture_scale=(35, 35),
                scale=(140, 1, 140), collider='box')


def create_wall(position, scale):
    return Entity(model='cube', color=rgb(120, 125, 140), texture='white_cube',
                  texture_scale=(max(scale[0], scale[2]) / 4, scale[1] / 4),
                  position=position, scale=scale, collider='box')


# outer walls
create_wall((-28.5, 5, 50), (43, 10, 5))     
create_wall((28.5, 5, 50), (43, 10, 5))
create_wall((-28.5, 5, -50), (43, 10, 5))    
create_wall((28.5, 5, -50), (43, 10, 5))
create_wall((50, 5, -28.5), (5, 10, 43))     
create_wall((50, 5, 28.5), (5, 10, 43))
create_wall((-50, 5, -28.5), (5, 10, 43))    
create_wall((-50, 5, 28.5), (5, 10, 43))


def create_gate(x, z, along_x, col):
    """Coloured gate frame + floor pad marking an entrance / exit."""
    if along_x:
        for sx in (-7.5, 7.5):
            Entity(model='cube', color=col, position=(x + sx, 6, z),
                   scale=(1.8, 12, 3), collider='box')
        Entity(model='cube', color=col, position=(x, 11.5, z), scale=(17, 1.5, 3))
        Entity(model='cube', color=col, position=(x, 0.06, z), scale=(12, 0.12, 7))
    else:
        for sz in (-7.5, 7.5):
            Entity(model='cube', color=col, position=(x, 6, z + sz),
                   scale=(3, 12, 1.8), collider='box')
        Entity(model='cube', color=col, position=(x, 11.5, z), scale=(3, 1.5, 17))
        Entity(model='cube', color=col, position=(x, 0.06, z), scale=(7, 0.12, 12))


ENTRANCE_COL = rgb(60, 140, 255)
EXIT_COL = rgb(60, 220, 110)
create_gate(0, -50, True, ENTRANCE_COL)   
create_gate(0, 50, True, EXIT_COL)       
create_gate(50, 0, False, EXIT_COL)       
create_gate(-50, 0, False, EXIT_COL)      


# trees
def create_tree(x, z, h=1.0):
    tree = Entity(position=(x, 0, z))
    Entity(parent=tree, model='cube', color=rgb(100, 65, 30),
           scale=(1.5, 5 * h, 1.5), y=2.5 * h, collider='box')
    greens = [rgb(40, 130, 50), rgb(55, 160, 60), rgb(30, 110, 45)]
    Entity(parent=tree, model='sphere', color=choice(greens), scale=(5.5 * h,) * 3, y=6 * h)
    Entity(parent=tree, model='sphere', color=choice(greens), scale=(4 * h,) * 3,
           position=(0.8, 8 * h, 0.4))
    Entity(parent=tree, model='sphere', color=choice(greens), scale=(3.6 * h,) * 3,
           position=(-0.9, 7.2 * h, -0.5))
    OBSTACLES.append((x, z, 2.5))
    return tree


# cars 
def create_car(x, z, rot, body_col):
    car = Entity(position=(x, 0, z), rotation_y=rot)
    Entity(parent=car, model='cube', color=body_col, scale=(2, 0.9, 4.4),
           position=(0, 0.8, 0), collider='box')
    Entity(parent=car, model='cube', color=rgb(150, 205, 235), scale=(1.8, 0.8, 2.4),
           position=(0, 1.65, -0.2), collider='box')
    for wx in (-1.05, 1.05):
        for wz in (-1.4, 1.4):
            Entity(parent=car, model='cube', color=rgb(20, 20, 20),
                   scale=(0.35, 0.8, 0.8), position=(wx, 0.4, wz))
    for hx in (-0.7, 0.7):
        Entity(parent=car, model='cube', color=rgb(255, 240, 150),
               scale=(0.4, 0.25, 0.06), position=(hx, 0.95, 2.2))
        Entity(parent=car, model='cube', color=rgb(230, 30, 30),
               scale=(0.4, 0.25, 0.06), position=(hx, 0.95, -2.2))
    OBSTACLES.append((x, z, 3))
    return car


# crates
def create_crate(x, z):
    Entity(model='cube', color=rgb(130, 90, 50), texture='white_cube',
           position=(x, 1, z), scale=(3, 2, 3), collider='box')
    OBSTACLES.append((x, z, 3))


# low hurdles
def create_hurdle(x, z, rot, length=7):
    h = Entity(position=(x, 0, z), rotation_y=rot)
    Entity(parent=h, model='cube', color=rgb(240, 130, 30), texture='white_cube',
           scale=(length, 1.0, 0.8), y=0.5, collider='box')
    Entity(parent=h, model='cube', color=rgb(250, 250, 250),
           scale=(length * 0.98, 0.18, 0.85), y=0.85)
    OBSTACLES.append((x, z, length / 2))


for tx, tz, th in [(-20, -20, 1.0), (22, -26, 1.2), (-32, 8, 1.1), (30, 14, 1.0),
                   (-8, 26, 1.2), (12, 32, 1.0), (-26, 36, 1.1), (33, -6, 1.0),
                   (0, 6, 1.3), (-38, -34, 1.0), (38, 36, 1.1)]:
    create_tree(tx, tz, th)

for cx, cz, cr, cc in [(-12, -8, 90, rgb(200, 40, 40)), (14, -12, 20, rgb(40, 90, 200)),
                       (-24, 22, -30, rgb(240, 190, 30)), (20, 24, 70, rgb(60, 170, 90)),
                       (-4, 14, 0, rgb(170, 90, 200))]:
    create_car(cx, cz, cr, cc)

for kx, kz in [(-15, -15), (15, -15), (-15, 15), (15, 15)]:
    create_crate(kx, kz)

for hx, hz, hr, hl in [(-6, -32, 0, 8), (8, -26, 0, 7), (-14, 0, 90, 8), (17, 3, 90, 7),
                       (0, 22, 0, 9), (-30, -10, 45, 6), (30, 30, -45, 6)]:
    create_hurdle(hx, hz, hr, hl)


def is_free(x, z):
    for ox, oz, r in OBSTACLES:
        if (x - ox) ** 2 + (z - oz) ** 2 < (r + 2) ** 2:
            return False
    return True

# PLAYER + GUN
player = FirstPersonController(position=SPAWN, speed=6, jump_height=2)
player.cursor.visible = False
player.cursor.color = rgb(0, 0, 0, 0)

GUN_BASE = Vec3(0.38, -0.34, 0.75)
gun = Entity(parent=camera, position=GUN_BASE)
Entity(parent=gun, model='cube', color=rgb(55, 55, 62), scale=(0.09, 0.13, 0.42))          # body
Entity(parent=gun, model='cube', color=rgb(25, 25, 28), scale=(0.045, 0.045, 0.4),
       position=(0, 0.03, 0.4))                                                              # barrel
Entity(parent=gun, model='cube', color=rgb(90, 90, 100), scale=(0.05, 0.04, 0.1),
       position=(0, 0.085, 0.12))                                                            # sight
Entity(parent=gun, model='cube', color=rgb(40, 40, 44), scale=(0.07, 0.2, 0.1),
       position=(0, -0.15, -0.1), rotation_x=-15)                                            # grip
Entity(parent=gun, model='cube', color=rgb(235, 190, 150), scale=(0.1, 0.1, 0.13),
       position=(0, -0.2, -0.1))                                                             # hand
Entity(parent=gun, model='cube', color=rgb(60, 95, 60), scale=(0.13, 0.13, 0.7),
       position=(0.03, -0.3, -0.5), rotation_x=-8)                                           # sleeve
muzzle = Entity(parent=gun, model='sphere', color=rgb(255, 210, 80), scale=0.13,
                position=(0, 0.03, 0.66), enabled=False)

# Park the player 
player.enabled = False


def set_cursor(visible):
    mouse.locked = not visible
    mouse.visible = visible


def freeze_player():
    player.enabled = False
    set_cursor(True)


def unfreeze_player():
    player.enabled = True
    set_cursor(False)


# TARGETS
SHIRTS = [rgb(220, 60, 60), rgb(60, 110, 220), rgb(70, 180, 90),
          rgb(170, 90, 200), rgb(240, 150, 40), rgb(40, 190, 200)]
PANTS = [rgb(40, 50, 90), rgb(60, 60, 60), rgb(90, 60, 40), rgb(30, 80, 70)]
SKINS = [rgb(240, 200, 165), rgb(215, 165, 125), rgb(160, 110, 75), rgb(110, 75, 50)]
HAIRS = [rgb(30, 25, 20), rgb(110, 70, 30), rgb(220, 190, 90), rgb(170, 40, 30)]
GOLD = rgb(255, 205, 40)


class Target(Entity):
    def __init__(self, position, golden=False):
        super().__init__(position=position, scale=cfg['size'])
        self.golden = golden
        self.alive = True
        self.value = cfg['value'] * (3 if golden else 1)
        self.speed = cfg['speed'] * uniform(0.85, 1.15) * (1.4 if golden else 1)
        self.phase = uniform(0, 6)
        self.check_timer = 0
        self.fire_timer = uniform(1.5, 4) if cfg['fire_rate'] > 0 else 0
        self.dest = self.pick_dest()

        shirt = GOLD if golden else choice(SHIRTS)
        pants = rgb(150, 110, 20) if golden else choice(PANTS)
        skin = choice(SKINS)
        hair = choice(HAIRS)

        # body + head are the "hit boxes"
        self.body = Entity(parent=self, model='cube', color=shirt, scale=(0.75, 0.9, 0.4),
                           position=(0, 1.25, 0), collider='box')
        self.head = Entity(parent=self, model='sphere', color=skin, scale=0.62,
                           position=(0, 1.97, 0), collider='sphere')
        self.body.target = self
        self.head.target = self
        self.body.is_head = False
        self.head.is_head = True
        self.hitboxes = [self.body, self.head]
        
        # Floating marker above the target
        self.marker = Entity(
        parent=self,
        model='sphere',
        color=rgb(255, 215, 0),
        scale=0.22,
        position=(0, 2.75, 0)
        )

        # hair + eyes
        Entity(parent=self, model='cube', color=hair, scale=(0.56, 0.17, 0.56),
               position=(0, 2.2, -0.02))
        for ex in (-0.12, 0.12):
            Entity(parent=self, model='sphere', color=color.black, scale=(0.09, 0.09, 0.05),
                   position=(ex, 2.0, 0.28))

        # arms (pivot at shoulder)
        self.left_arm = Entity(parent=self, position=(-0.5, 1.6, 0))
        self.right_arm = Entity(parent=self, position=(0.5, 1.6, 0))
        for arm in (self.left_arm, self.right_arm):
            Entity(parent=arm, model='cube', color=shirt, scale=(0.22, 0.6, 0.22), position=(0, -0.3, 0))
            Entity(parent=arm, model='cube', color=skin, scale=(0.2, 0.2, 0.2), position=(0, -0.7, 0))
        if cfg['fire_rate'] > 0:   # later levels: targets carry a gun
            Entity(parent=self.right_arm, model='cube', color=rgb(30, 30, 30),
                   scale=(0.1, 0.12, 0.5), position=(0, -0.7, 0.3))

        # legs 
        self.left_leg = Entity(parent=self, position=(-0.2, 0.8, 0))
        self.right_leg = Entity(parent=self, position=(0.2, 0.8, 0))
        for leg in (self.left_leg, self.right_leg):
            Entity(parent=leg, model='cube', color=pants, scale=(0.28, 0.8, 0.3), position=(0, -0.4, 0))
            Entity(parent=leg, model='cube', color=rgb(25, 25, 25), scale=(0.3, 0.12, 0.42),
                   position=(0, -0.76, 0.06))

    # helpers
    def pick_dest(self):
        for _ in range(15):
            x, z = uniform(-38, 38), uniform(-32, 42)
            if is_free(x, z):
                return Vec3(x, 0, z)
        return Vec3(uniform(-30, 30), 0, uniform(-30, 30))

    def update(self):
        if state != 'playing' or not self.alive:
            return
        t = time.time()
        self.marker.rotation_y += 140 * time.dt
        self.marker.y = 2.75 + sin(t * 3 + self.phase) * 0.08

        dx, dz = self.dest.x - self.x, self.dest.z - self.z
        d = sqrt(dx * dx + dz * dz)
        if d < 0.8:
            self.dest = self.pick_dest()
        else:
            nx, nz = dx / d, dz / d
            self.check_timer -= time.dt
            if self.check_timer <= 0:                       # look ahead for props
                self.check_timer = 0.25
                ahead = raycast(self.world_position + Vec3(0, 0.6, 0), Vec3(nx, 0, nz),
                                distance=2.4, ignore=self.hitboxes)
                if ahead.hit:
                    self.dest = self.pick_dest()
            self.x += nx * self.speed * time.dt
            self.z += nz * self.speed * time.dt
            self.rotation_y = degrees(atan2(dx, dz))
            swing = sin(t * (4 + self.speed * 1.6) + self.phase)
            self.left_arm.rotation_x = swing * 35
            self.right_arm.rotation_x = -swing * 35
            self.left_leg.rotation_x = -swing * 35
            self.right_leg.rotation_x = swing * 35

        if cfg['fire_rate'] > 0:
            self.fire_timer -= time.dt
            if self.fire_timer <= 0:
                self.fire_timer = cfg['fire_rate'] * uniform(0.8, 1.3)
                self.try_shoot()

    def try_shoot(self):
        """Fire at the player. Cover (trees, cars, crates, hurdles) blocks the shot."""
        global health
        dx, dz = player.x - self.x, player.z - self.z
        flat = sqrt(dx * dx + dz * dz)
        if flat > 45 or flat < 3:
            return
        origin = Vec3(self.x + dx / flat * 1.6, 1.6, self.z + dz / flat * 1.6)
        aim = Vec3(player.x, player.y + (0.7 if crouching else 1.6), player.z)
        direction = (aim - origin).normalized()
        dist = (aim - origin).length()
        hit = raycast(origin, direction, distance=dist, ignore=self.hitboxes)
        end = hit.world_point if hit.hit else aim
        bullet = Entity(model='sphere', color=rgb(255, 230, 90), scale=0.18, position=origin)
        bullet.animate_position(end, duration=0.12, curve=curve.linear)
        destroy(bullet, delay=0.13)
        if not hit.hit and random() < cfg['accuracy']:
            health -= cfg['damage']
            damage_flash.color = rgb(255, 0, 0, 120)
            damage_flash.animate_color(rgb(255, 0, 0, 0), duration=0.4)
            if health <= 0:
                health = 0
                fail_level("You were taken out!")

    def on_hit(self, headshot):
        global level_score, shots_hit
        self.alive = False
        shots_hit += 1
        pts = self.value * (2 if headshot else 1)
        level_score += pts
        for hb in self.hitboxes:
            hb.collider = None
        self.marker.enabled = False
        self.animate('rotation_x', -90, duration=0.3)
        if self in targets:
            targets.remove(self)
        destroy(self, delay=0.9)
        invoke(spawn_target, delay=1.0)
        label = f"+{pts}"
        if headshot:
            label += "  HEADSHOT!"
        if self.golden:
            label += "  GOLD!"
        float_text(label, rgb(255, 215, 60) if (headshot or self.golden) else color.white)
        flash_crosshair(rgb(255, 60, 60))


def spawn_target():
    if state != 'playing' or len(targets) >= cfg['targets']:
        return
    for _ in range(25):
        x, z = uniform(-38, 38), uniform(-28, 42)
        if is_free(x, z) and sqrt((x - player.x) ** 2 + (z - player.z) ** 2) > 14:
            break
    targets.append(Target(Vec3(x, 0, z), golden=random() < cfg['golden']))


def clear_targets():
    for t in list(targets):
        destroy(t)
    targets.clear()


# HUD
hud = Entity(parent=camera.ui, enabled=False)

Entity(parent=hud, model='quad', color=rgb(10, 14, 24, 170), scale=(2, 0.075), y=0.462)
Entity(parent=hud, model='quad', color=rgb(255, 170, 30), scale=(2, 0.004), y=0.4245)

level_text = Text(parent=hud, text='', position=(-0.85, 0.47), origin=(-0.5, 0), scale=1.3,
                  color=rgb(255, 170, 30))
score_text = Text(parent=hud, text='', position=(0, 0.472), origin=(0, 0), scale=1.7, color=color.white)
time_text = Text(parent=hud, text='', position=(0.85, 0.47), origin=(0.5, 0), scale=1.5, color=color.white)
best_text = Text(parent=hud, text='', position=(0.85, 0.40), origin=(0.5, 0), scale=0.9,
                 color=rgb(180, 190, 210))
goal_text = Text(parent=hud, text='', position=(0, 0.385), origin=(0, 0), scale=0.9,
                 color=rgb(180, 190, 210))
Entity(parent=hud, model='quad', color=rgb(0, 0, 0, 160), scale=(0.5, 0.012), y=0.41)
goal_fill = Entity(parent=hud, model='quad', color=rgb(70, 220, 110), origin=(-0.5, 0),
                   scale=(0.0001, 0.012), position=(-0.25, 0.41))

# health bar
Text(parent=hud, text='HEALTH', position=(-0.85, -0.395), origin=(-0.5, 0), scale=0.8,
     color=rgb(180, 190, 210))
Entity(parent=hud, model='quad', color=rgb(0, 0, 0, 170), scale=(0.31, 0.032),
       position=(-0.695, -0.43))
health_fill = Entity(parent=hud, model='quad', color=rgb(70, 220, 110), origin=(-0.5, 0),
                     scale=(0.3, 0.024), position=(-0.85, -0.43))

# ammo
Text(parent=hud, text='AMMO', position=(0.85, -0.395), origin=(0.5, 0), scale=0.8,
     color=rgb(180, 190, 210))
ammo_text = Text(parent=hud, text='', position=(0.85, -0.435), origin=(0.5, 0), scale=1.7,
                 color=color.white)

Text(parent=hud, text='WASD move  |  SPACE jump  |  SHIFT sprint  |  CTRL crouch  |  CLICK shoot  |  R reload  |  P pause',
     position=(0, -0.48), origin=(0, 0), scale=0.75, color=rgb(190, 200, 220, 200))

# crosshair
crosshair = Entity(parent=camera.ui, enabled=False)
crosshair_parts = [
    Entity(parent=crosshair, model='quad', color=color.white, position=(px, py), scale=(sx, sy))
    for px, py, sx, sy in [(0, 0.024, 0.003, 0.016), (0, -0.024, 0.003, 0.016),
                           (0.024, 0, 0.016, 0.003), (-0.024, 0, 0.016, 0.003),
                           (0, 0, 0.004, 0.004)]
]

damage_flash = Entity(parent=camera.ui, model='quad', color=rgb(255, 0, 0, 0),
                      scale=(3, 2), z=0.5)

banner = Text(text='', origin=(0, 0), y=0.2, scale=2, color=rgb(255, 215, 60), enabled=False)

_last = {}


def set_text(t, value):
    if _last.get(t) != value:
        _last[t] = value
        t.text = value


def flash_crosshair(col):
    for p in crosshair_parts:
        p.color = col
    invoke(reset_crosshair, delay=0.12)


def reset_crosshair():
    for p in crosshair_parts:
        p.color = color.white


def float_text(msg, col):
    t = Text(text=msg, origin=(0, 0), position=(uniform(-0.04, 0.04), 0.08), scale=2, color=col)
    t.animate_y(0.22, duration=0.7)
    destroy(t, delay=0.7)


def show_banner(msg, duration=3):
    global banner_token
    banner_token += 1
    banner.text = msg
    banner.enabled = True
    invoke(hide_banner, banner_token, delay=duration)


def hide_banner(token):
    if token == banner_token:
        banner.enabled = False

def refresh_hud():
    set_text(level_text, f"LEVEL {current_level + 1} - {cfg['name'].upper()}")
    set_text(score_text, f"SCORE  {banked_score + level_score}")
    set_text(goal_text, f"Level goal: {min(level_score, cfg['goal'])} / {cfg['goal']}")
    mins, secs = divmod(max(0, int(time_left)), 60)
    set_text(time_text, f"{mins:02d}:{secs:02d}")
    time_text.color = rgb(255, 80, 80) if time_left < 10 else color.white
    set_text(best_text, f"BEST  {max(high_score, banked_score + level_score)}")
    goal_fill.scale_x = max(0.0001, 0.5 * min(1, level_score / cfg['goal']))
    health_fill.scale_x = max(0.0001, 0.3 * health / 100)
    health_fill.color = (rgb(70, 220, 110) if health > 50
                         else rgb(255, 170, 30) if health > 25 else rgb(230, 50, 50))
    if reloading:
        set_text(ammo_text, "RELOADING")
    else:
        set_text(ammo_text, f"{ammo} / {MAG_SIZE}")

# MENU PANELS
class MenuPanel(Entity):
    def __init__(self, title, info_lines, buttons, title_color=color.white):
        super().__init__(parent=camera.ui, z=-1, enabled=False)
        n = len(buttons)
        self.h = 0.24 + 0.04 * len(info_lines) + 0.095 * n
        w = 0.78
        Entity(parent=self, model='quad', color=rgb(0, 0, 0, 170), scale=(3, 2), z=0)
        Entity(parent=self, model='quad', color=rgb(28, 34, 52), scale=(w, self.h), z=-0.1)
        Entity(parent=self, model='quad', color=rgb(255, 170, 30), scale=(w, 0.01),
               y=self.h / 2 - 0.005, z=-0.15)
        self.title = Text(parent=self, text=title, origin=(0, 0), position=(0, self.h / 2 - 0.075, -0.2),
                          scale=2.4, color=title_color)
        self.info_texts = []
        self.base_top = self.h / 2 - 0.15
        self.set_info(info_lines)
        for i, (label, fn) in enumerate(buttons):
            y = -self.h / 2 + 0.07 + 0.095 * (n - 1 - i)
            Button(parent=self, text=label, scale=(0.42, 0.07), position=(0, y, -0.2),
                   color=rgb(45, 90, 170), highlight_color=rgb(70, 130, 230),
                   pressed_color=rgb(30, 60, 120), on_click=fn)

    def set_info(self, lines):
        for t in self.info_texts:
            destroy(t)
        self.info_texts = []
        for i, line in enumerate(lines):
            self.info_texts.append(Text(parent=self, text=line, origin=(0, 0), scale=1,
                                        position=(0, self.base_top - 0.04 * i, -0.2),
                                        color=rgb(200, 210, 230)))


def show_panel(panel):
    for p in all_panels:
        p.enabled = False
    if panel:
        panel.enabled = True


def quit_game():
    application.quit()


def accuracy_text():
    return f"Accuracy: {int(100 * shots_hit / max(1, shots_fired))}%"

# GAME FLOW
def start_new_game():
    global banked_score
    banked_score = 0
    start_level(0)


def start_level(index):
    global current_level, cfg, level_score, time_left, health, ammo, reloading
    global state, shots_fired, shots_hit
    current_level = index
    cfg = LEVELS[index]
    clear_targets()
    level_score = 0
    time_left = float(cfg['time'])
    health = 100
    ammo = MAG_SIZE
    reloading = False
    shots_fired = shots_hit = 0
    player.position = SPAWN
    player.rotation_y = 0
    player.camera_pivot.rotation_x = 0
    show_panel(None)
    hud.enabled = True
    crosshair.enabled = True
    unfreeze_player()
    state = 'playing'
    for _ in range(cfg['targets']):
        spawn_target()
    msg = f"LEVEL {index + 1}: {cfg['name'].upper()}\nScore {cfg['goal']} points in {cfg['time']} seconds"
    if cfg['fire_rate'] > 0:
        msg += "\nTargets shoot back - use trees, cars and barriers for cover!"
    show_banner(msg, 3.5)
    refresh_hud()


def complete_level():
    global state, banked_score
    state = 'level_complete'
    bonus = int(time_left) * 2
    banked_score += level_score + bonus
    save_high_score(banked_score)
    freeze_player()
    lines = [f"Level score: {level_score}", f"Time bonus: +{bonus}",
             f"Total score: {banked_score}", accuracy_text()]
    if current_level < len(LEVELS) - 1:
        next_panel.title.text = f"LEVEL {current_level + 1} COMPLETE!"
        next_panel.set_info(lines)
        show_panel(next_panel)
    else:
        win_panel.set_info(lines + [f"High score: {high_score}"])
        global_state_won()
    refresh_hud()


def global_state_won():
    global state
    state = 'won'
    show_panel(win_panel)


def fail_level(reason):
    global state
    if state != 'playing':
        return
    state = 'game_over'
    save_high_score(banked_score + level_score)
    freeze_player()
    over_panel.set_info([reason, f"Level {current_level + 1} score: {level_score} / {cfg['goal']}",
                         f"Total score: {banked_score + level_score}",
                         f"High score: {high_score}", accuracy_text()])
    show_panel(over_panel)
    refresh_hud()


def next_level():
    start_level(current_level + 1)


def retry_level():
    start_level(current_level)


def restart_all():
    start_new_game()


def go_to_menu():
    global state
    state = 'menu'
    clear_targets()
    freeze_player()
    hud.enabled = False
    crosshair.enabled = False
    show_panel(menu_panel)


def toggle_pause():
    global state
    if state == 'playing':
        state = 'paused'
        freeze_player()
        show_panel(pause_panel)
    elif state == 'paused':
        resume_game()


def resume_game():
    global state
    state = 'playing'
    show_panel(None)
    unfreeze_player()


def start_reload():
    global reloading
    if reloading or ammo >= MAG_SIZE or state != 'playing':
        return
    reloading = True
    invoke(finish_reload, delay=RELOAD_TIME)


def finish_reload():
    global ammo, reloading
    ammo = MAG_SIZE
    reloading = False


def shoot():
    global ammo, last_shot, shots_fired
    if state != 'playing' or reloading:
        return
    now = time.time()
    if now - last_shot < FIRE_DELAY:
        return
    if ammo <= 0:
        start_reload()
        return
    last_shot = now
    ammo -= 1
    shots_fired += 1

    # recoil + muzzle flash
    gun.z = GUN_BASE.z - 0.09
    gun.rotation_x = -6
    gun.animate('z', GUN_BASE.z, duration=0.1)
    gun.animate('rotation_x', 0, duration=0.12)
    muzzle.enabled = True
    invoke(setattr, muzzle, 'enabled', False, delay=0.05)

    hit = raycast(camera.world_position, camera.forward, distance=150, ignore=[player])
    if hit.hit:
        tgt = getattr(hit.entity, 'target', None)
        if tgt is not None and tgt.alive:
            tgt.on_hit(getattr(hit.entity, 'is_head', False))
        else:
            spark = Entity(model='sphere', color=rgb(255, 220, 120), scale=0.2,
                           position=hit.world_point)
            destroy(spark, delay=0.12)
    if ammo <= 0:
        start_reload()
# INPUT + UPDATE
def input(key):
    if key == 'left mouse down':
        shoot()
    elif key == 'r':
        start_reload()
    elif key == 'p':
        toggle_pause()


def update():
    global time_left, crouching
    if state != 'playing':
        return

    crouching = bool(held_keys['left control'] or held_keys['c'])
    goal_y = 1.1 if crouching else 2
    player.camera_pivot.y = lerp(player.camera_pivot.y, goal_y, min(1, 12 * time.dt))
    player.speed = 3 if crouching else (9 if held_keys['left shift'] else 6)

    player.x = clamp(player.x, -62, 62)
    player.z = clamp(player.z, -62, 62)
    if player.y < -5:
        player.position = SPAWN

    # gun movement while walking
    moving = any(held_keys[k] for k in ('w', 'a', 's', 'd'))
    gun.y = GUN_BASE.y + (sin(time.time() * 9) * 0.008 if moving else 0)
    gun.x = GUN_BASE.x + (sin(time.time() * 4.5) * 0.006 if moving else 0)

    time_left -= time.dt
    if level_score >= cfg['goal']:
        complete_level()
        return
    if time_left <= 0:
        time_left = 0
        fail_level("Time is up!")
        return
    refresh_hud()
# PANELS
menu_panel = MenuPanel(
    'TARGET SHOOTER',
    ["Shoot the moving targets before time runs out!",
     "Headshots score double. Golden targets score triple.",
     "WASD move | SPACE jump | SHIFT sprint | CTRL crouch",
     "LEFT CLICK shoot | R reload | P pause",
     "Later levels shoot back - hide behind cover!"],
    [('START GAME', start_new_game), ('QUIT', quit_game)],
    title_color=rgb(255, 170, 30))

pause_panel = MenuPanel(
    'PAUSED', ["Take a breath, soldier."],
    [('RESUME', resume_game), ('RESTART LEVEL', retry_level),
     ('MAIN MENU', go_to_menu), ('QUIT GAME', quit_game)])

next_panel = MenuPanel(
    'LEVEL COMPLETE!', [''],
    [('NEXT LEVEL', next_level), ('MAIN MENU', go_to_menu), ('EXIT GAME', quit_game)],
    title_color=rgb(70, 220, 110))

over_panel = MenuPanel(
    'GAME OVER', [''],
    [('PLAY AGAIN', retry_level), ('MAIN MENU', go_to_menu), ('EXIT GAME', quit_game)],
    title_color=rgb(240, 70, 70))

win_panel = MenuPanel(
    'YOU WIN!', [''],
    [('PLAY AGAIN', restart_all), ('MAIN MENU', go_to_menu), ('EXIT GAME', quit_game)],
    title_color=rgb(255, 215, 60))

all_panels = [menu_panel, pause_panel, next_panel, over_panel, win_panel]

go_to_menu()
app.run()