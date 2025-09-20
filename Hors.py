import pygame
import random
import sys
import math

pygame.init()

# --- Window setup ---
WIDTH, HEIGHT = 1200, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Horse Racing Simulator - Capsule Track with Finish Line")

clock = pygame.time.Clock()
font = pygame.font.SysFont("Arial", 20)

# --- Horse setup ---
horse_flag_colors = {
    "Silence Suzuka": [(255, 255, 255), (79, 179, 59), (255, 255, 0)],   
    "Tokai Teio": [(255, 255, 255), (10, 63, 255), (245, 107, 255)],       
    "Grass Wonder": [(0, 8, 153), (122, 7, 28), (0, 8, 153)],         
    "Symboli Rudolf": [(102, 53, 4), (2, 48, 0), (255, 217, 0)],
    "Special Week": [(184, 0, 204), (255, 255, 255), (136, 0, 150)],
    "Gold Ship": [(255, 255, 255), (255, 0, 25), (235, 235, 235)],
    "Mejiro McQueen": [(255, 255, 255), (170, 200, 255), (0, 80, 200)],
    "Taiki Shuttle": [(255, 120, 0), (255, 255, 255), (0, 180, 0)],
    "Hishi Amazon": [(0, 0, 0), (200, 0, 50), (255, 255, 255)],
    "Narita Brian": [(0, 0, 120), (255, 255, 255), (200, 0, 0)],
    "Agnes Tachyon": [(180, 255, 180), (255, 255, 255), (60, 160, 60)],
    "Daiwa Scarlet": [(255, 0, 60), (255, 255, 255), (255, 140, 0)],
    "Vodka": [(50, 50, 50), (255, 255, 255), (120, 0, 0)],
    "Kitasan Black": [(0, 0, 0), (255, 215, 0), (255, 255, 255)],
    "Satono Diamond": [(100, 200, 255), (255, 255, 255), (150, 150, 255)],
    "T.M. Opera O": [(255, 200, 0), (255, 255, 255), (220, 40, 40)],
}

horses = [
    {"name": "Silence Suzuka", "strategy": "nige"},
    {"name": "Tokai Teio", "strategy": "senko"},
    {"name": "Grass Wonder", "strategy": "sashi"},
    {"name": "Symboli Rudolf", "strategy": "senko"},
    {"name": "Special Week", "strategy": "sashi"},
    {"name": "Gold Ship", "strategy": "oikomi"},
    {"name": "Mejiro McQueen", "strategy": "senko"},
    {"name": "Taiki Shuttle", "strategy": "senko"},
    {"name": "Hishi Amazon", "strategy": "oikomi"},
    {"name": "Narita Brian", "strategy": "sashi"},
    {"name": "Agnes Tachyon", "strategy": "nige"},
    {"name": "Daiwa Scarlet", "strategy": "senko"},
    {"name": "Vodka", "strategy": "senko"},
    {"name": "Kitasan Black", "strategy": "senko"},
    {"name": "Satono Diamond", "strategy": "sashi"},
    {"name": "T.M. Opera O", "strategy": "senko"},
]

# --- Track setup ---
oval_margin = 100
track_rect = pygame.Rect(oval_margin, oval_margin, WIDTH - 2*oval_margin, HEIGHT - 2*oval_margin)
r = track_rect.height / 2.0                 # base radius used to define the base perimeter
straight_len = track_rect.width - 2.0 * r
# base/ reference segment lengths (use base r)
seg1 = straight_len
seg2 = math.pi * r
seg3 = straight_len
seg4 = math.pi * r
track_perimeter = seg1 + seg2 + seg3 + seg4  # base perimeter (used for speeds & finish)

center_y = track_rect.top + r
left_circle_cx = track_rect.left + r
right_circle_cx = track_rect.left + r + straight_len

lane_inset = 12
lane_spacing = 2
laps = 1

# Finish line (visual)
finish_x = track_rect.left + r + (straight_len // 2)
finish_y1 = track_rect.top - 20
finish_y2 = track_rect.top + 60

# --- Reset positions ---
def reset_positions():
    for i, h in enumerate(horses):
        # progress is along the BASE/reference track (no lane-specific scaling here)
        h["progress"] = 0.0        # base progress for segment detection, speed, finish
        h["lane_index"] = i
        h["finished"] = False
        h["total_progress"] = 0.0  # optional (kept for compatibility)

reset_positions()
race_over = False
winner = None

# --- Speed curves (strategies) ---
def get_speed(strategy, progress, track_length):
    """Return a speed amount (units per frame) for this strategy based on base progress."""
    ratio = (progress % track_length) / track_length
    base = 2

    if strategy == "nige": 
        if ratio < 0.33:
            return base * random.uniform(1.015, 1.415)
        elif ratio < 0.66:
            return base * random.uniform(0.93, 1.3)
        else:
            return base * random.uniform(0.7, 1)

    elif strategy == "senko":
        if ratio < 0.33:
            return base * random.uniform(0.8, 1.2)
        elif ratio < 0.66:
            return base * random.uniform(0.8, 1.2)
        else:
            return base * random.uniform(1.1, 1.3)

    elif strategy == "sashi": 
        if ratio < 0.33:
            return base * random.uniform(0.75, 1.1)
        elif ratio < 0.66:
            return base * random.uniform(0.8, 1.2)
        else:
            return base * random.uniform(1.25, 1.49)

    elif strategy == "oikomi": 
        if ratio < 0.33:
            return base * random.uniform(0.7, 1)
        elif ratio < 0.66:
            return base * random.uniform(0.8, 1.2)
        else:
            return base * random.uniform(1.5, 1.75)

# --- Get position (map base progress -> lane coordinates) ---
def get_position(base_progress, lane_index=0, finished=False):
    """
    base_progress: horse progress along the base/reference track (not lane-specific).
    This function maps that base progress to the lane's x,y so horses on different lane radii
    have corresponding angular positions on turns (avoid outer lanes 'surging' on straights).
    """
    if finished:
        lane_offset = lane_inset + lane_index * lane_spacing
        x = finish_x
        y = center_y - (r - lane_offset)
        return int(x), int(y)

    # lane radius (smaller for inner lanes)
    r_lane = r - (lane_inset + lane_index * lane_spacing)

    # base (reference) segment lengths (we already defined seg1..seg4 using base r)
    seg1_base = seg1
    seg2_base = seg2
    seg3_base = seg3
    seg4_base = seg4

    p = base_progress % track_perimeter

    # Top straight (same x offset for all lanes; y depends on lane radius)
    if p < seg1_base:
        x = track_rect.left + r + p
        y = center_y - r_lane
        return int(x), int(y)

    # Right curve: compute the angle using base arc length (so angular position matches across lanes)
    if p < seg1_base + seg2_base:
        s_ref = p - seg1_base                    # distance along the base curve
        # angle increment along the quarter circle = s_ref / base_r  (since s = r * theta)
        theta = -math.pi/2.0 + (s_ref / r)       # base_r == r
        cx, cy = right_circle_cx, center_y
        x = cx + r_lane * math.cos(theta)
        y = cy + r_lane * math.sin(theta)
        return int(x), int(y)

    # Bottom straight
    if p < seg1_base + seg2_base + seg3_base:
        s = p - (seg1_base + seg2_base)
        x = track_rect.right - r - s
        y = center_y + r_lane
        return int(x), int(y)

    # Left curve: similar mapping with base angle
    s_ref = p - (seg1_base + seg2_base + seg3_base)
    theta = math.pi/2.0 + (s_ref / r)
    cx, cy = left_circle_cx, center_y
    x = cx + r_lane * math.cos(theta)
    y = cy + r_lane * math.sin(theta)
    return int(x), int(y)

# --- Draw track ---
def draw_track():
    pygame.draw.rect(screen, (80, 80, 80), track_rect, border_radius=int(r), width=0)
    inner_rect = track_rect.inflate(-40, -40)
    pygame.draw.rect(screen, (34, 139, 34), inner_rect, border_radius=int(r - 20), width=0)
    pygame.draw.rect(screen, (200, 200, 200), track_rect, width=5, border_radius=int(r))
    pygame.draw.line(screen, (255, 255, 255), (finish_x, finish_y1), (finish_x, finish_y2), 5)

# --- Main loop ---
running = True
while running:
    screen.fill((34, 139, 34))

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
            reset_positions()
            race_over = False
            winner = None

    draw_track()

    # Update running horses (progress is along the base/reference track)
    for h in horses:
        if not h["finished"]:
            speed = get_speed(h["strategy"], h["progress"], track_perimeter)
            h["progress"] += speed
            h["total_progress"] += speed

            # Finish only when base progress covers a full lap AND the horse is physically at the finish
            if h["progress"] >= track_perimeter:
                x, y = get_position(h["progress"], h["lane_index"], finished=False)
                lane_top_y = center_y - (r - (lane_inset + h["lane_index"] * lane_spacing))
                if abs(y - lane_top_y) < 5 and x >= finish_x:
                    h["finished"] = True
                    if winner is None:
                        winner = h
                        race_over = True

    # Draw horses (map base progress -> lane coordinates)
    for h in horses:
        x, y = get_position(h["progress"], lane_index=h["lane_index"], finished=h["finished"])
        width, height = 28, 16
        stripe_width = width // 3
        for i, color in enumerate(horse_flag_colors[h["name"]]):
            rect = pygame.Rect(x - width//2 + i*stripe_width, y - height//2, stripe_width, height)
            pygame.draw.rect(screen, color, rect)
        label = font.render(h["name"], True, (0, 0, 0))
        screen.blit(label, (x - label.get_width() // 2, y + height//2 + 2))

    if race_over and winner:
        win_text = font.render(f"Winner: {winner['name']} ({winner['strategy']}) — press SPACE to race again", True, (255, 255, 255))
        screen.blit(win_text, (WIDTH//2 - win_text.get_width()//2, 10))

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
sys.exit()
