from tkinter import *
import random
import sys

# --- Constants ---
GAME_WIDTH = 700
GAME_HEIGHT = 700
SPEED = 100  # Lower is faster (ms delay)
SPACE_SIZE = 50
BODY_PARTS = 3
SNAKE1_COLOR = "#00FF00"  # Green (P1 - W, A, S, D)
SNAKE2_COLOR = "#0000FF"  # Blue (P2 - Arrows)
FOOD_COLOR = "#FF0000"  # Red
BACKGROUND_COLOR = "#000000"
WALL_COLOR = "#8B4513"  # Muddy Brown (2P Game Over Boundary)

# --- Global State ---
window = Tk()
canvas = None
label = None
score1 = 0
score2 = 0
direction1 = 'down'
direction2 = 'up'
game_running = False
game_mode = None  # "single" or "two"
snake1 = None
snake2 = None
food = None
initial_screen_widgets = []
pause_id = None  # Used to track the scheduled next_turn call


# --- Classes ---
class Snake:
    """Represents a snake with its unique color, starting position, and controls."""

    # MODIFIED: Added initial_direction to correctly stagger body parts
    def __init__(self, color, start_x, start_y, tag_id, initial_direction):
        self.color = color
        self.tag_id = tag_id
        self.coordinates = []
        self.squares = []

        x, y = start_x, start_y

        # Initialize snake body coordinates, ensuring segments are staggered
        # This prevents immediate self-collision on game start
        for i in range(BODY_PARTS):
            if initial_direction == 'down':
                # Body segments stack up (decreasing Y) behind the head (i=0)
                self.coordinates.append([x, y - i * SPACE_SIZE])
            elif initial_direction == 'up':
                # Body segments stack down (increasing Y) behind the head (i=0)
                self.coordinates.append([x, y + i * SPACE_SIZE])
            elif initial_direction == 'right':
                # Body segments stack left (decreasing X) behind the head (i=0)
                self.coordinates.append([x - i * SPACE_SIZE, y])
            elif initial_direction == 'left':
                # Body segments stack right (increasing X) behind the head (i=0)
                self.coordinates.append([x + i * SPACE_SIZE, y])
            else:
                # Default to stacking upwards if direction is unexpected
                self.coordinates.append([x, y - i * SPACE_SIZE])

        # Draw the initial snake
        for x_coord, y_coord in self.coordinates:
            square = canvas.create_rectangle(x_coord, y_coord, x_coord + SPACE_SIZE, y_coord + SPACE_SIZE,
                                             fill=self.color, tags=self.tag_id)
            self.squares.append(square)


class Food:
    """Represents the single food item."""

    def __init__(self):
        self.coordinates = [0, 0]  # Placeholder
        self.new_food_location()

    def new_food_location(self):
        """Generates a random location for the food and draws it."""

        # Calculate max grid index
        max_x = (GAME_WIDTH // SPACE_SIZE) - 1
        max_y = (GAME_HEIGHT // SPACE_SIZE) - 1

        # Set spawn bounds based on game mode (2P avoids wall cells)
        min_spawn_index = 0
        max_spawn_index_x = max_x
        max_spawn_index_y = max_y

        if game_mode == "two":
            min_spawn_index = 1
            max_spawn_index_x = max_x - 1
            max_spawn_index_y = max_y - 1

        while True:
            # Generate coordinates within the safe zone
            x = random.randint(min_spawn_index, max_spawn_index_x) * SPACE_SIZE
            y = random.randint(min_spawn_index, max_spawn_index_y) * SPACE_SIZE

            # Simple check to avoid spawning inside snake bodies
            if snake1 and [x, y] in snake1.coordinates:
                continue
            if snake2 and game_mode == "two" and [x, y] in snake2.coordinates:
                continue

            self.coordinates = [x, y]
            break

        # Draw the food
        canvas.delete("food")  # Ensure any old food is removed (if new_food_location is called mid-game)
        canvas.create_oval(x, y, x + SPACE_SIZE, y + SPACE_SIZE, fill=FOOD_COLOR, tags="food")


# --- Game Logic Functions ---

def next_turn():
    """The main game loop, called repeatedly."""
    global direction1, direction2, game_running, snake1, snake2, food, pause_id

    if not game_running:
        return

    # --- Move Snake 1 ---
    move_snake(snake1, direction1, 1)

    # --- Move Snake 2 (Only in Two-Player Mode) ---
    if game_mode == "two":
        move_snake(snake2, direction2, 2)

    # --- Check for Game Over Conditions ---
    if check_collisions():
        game_over()
        return

    # Schedule the next turn
    pause_id = window.after(SPEED, next_turn)


def move_snake(current_snake, current_direction, player_id):
    """Handles movement, food consumption, and boundary checks for a single snake."""
    global food, score1, score2, game_mode

    x, y = current_snake.coordinates[0]

    # Calculate potential new head coordinates
    if current_direction == "up":
        y -= SPACE_SIZE
    elif current_direction == "down":
        y += SPACE_SIZE
    elif current_direction == "left":
        x -= SPACE_SIZE
    elif current_direction == "right":
        x += SPACE_SIZE

    # --- SINGLE PLAYER (1P) Warping Boundary Logic ---
    if game_mode == "single":
        if x < 0:
            x = GAME_WIDTH - SPACE_SIZE
        elif x >= GAME_WIDTH:
            x = 0

        if y < 0:
            y = GAME_HEIGHT - SPACE_SIZE
        elif y >= GAME_HEIGHT:
            y = 0
    # ----------------------------------------------------

    # Insert new head coordinates
    current_snake.coordinates.insert(0, (x, y))

    # Create the new head square on the canvas
    square = canvas.create_rectangle(x, y, x + SPACE_SIZE, y + SPACE_SIZE, fill=current_snake.color)
    current_snake.squares.insert(0, square)

    # Check for food collision
    if x == food.coordinates[0] and y == food.coordinates[1]:
        # Food eaten! Update score
        if player_id == 1:
            score1 += 1
        else:  # player_id == 2
            score2 += 1

        update_score_label()

        # Delete the food item from the canvas and create a new one
        canvas.delete("food")
        food.new_food_location()
    else:
        # If no food, delete the last body part (moving the snake)
        del current_snake.coordinates[-1]
        canvas.delete(current_snake.squares[-1])
        del current_snake.squares[-1]


def change_direction(event, player_id):
    """Updates the snake's direction based on key event, preventing immediate reversal."""
    global direction1, direction2

    if not game_running:
        return

    # Determine direction based on the key pressed
    key = event.keysym
    new_direction = None

    if player_id == 1:  # Green Snake (W, A, S, D)
        if key in ('w', 'W'):
            new_direction = 'up'
        elif key in ('s', 'S'):
            new_direction = 'down'
        elif key in ('a', 'A'):
            new_direction = 'left'
        elif key in ('d', 'D'):
            new_direction = 'right'
        current_direction = direction1

    elif player_id == 2:  # Blue Snake (Arrow Keys)
        if key == 'Up':
            new_direction = 'up'
        elif key == 'Down':
            new_direction = 'down'
        elif key == 'Left':
            new_direction = 'left'
        elif key == 'Right':
            new_direction = 'right'
        current_direction = direction2

    if new_direction is None:
        return  # Ignore non-movement keys

    # Logic to prevent immediate reversal
    if new_direction == 'left' and current_direction != 'right':
        current_direction = new_direction
    elif new_direction == 'right' and current_direction != 'left':
        current_direction = new_direction
    elif new_direction == 'up' and current_direction != 'down':
        current_direction = new_direction
    elif new_direction == 'down' and current_direction != 'up':
        current_direction = new_direction

    # Apply the new direction
    if player_id == 1:
        direction1 = current_direction
    else:
        direction2 = current_direction


def check_collisions():
    """Checks for self-collision, wall collision (2P only), and inter-snake collision (2P only)."""

    # 1. Check Wall/Self-Collision for Snake 1
    if check_snake_collision(snake1):
        return True

    # 2. Check Wall/Self-Collision for Snake 2 (Two-player mode only)
    if game_mode == "two" and check_snake_collision(snake2):
        return True

    # 3. Check Inter-Snake Collision (Two-player mode only)
    if game_mode == "two" and check_inter_snake_collision(snake1, snake2):
        return True

    return False


def check_snake_collision(current_snake):
    """Checks if a snake hits the wall (2P) or itself (1P/2P)."""
    x, y = current_snake.coordinates[0]

    # Wall collision (Boundary hit) - ONLY in Two Player Mode
    if game_mode == "two":
        # The snake dies if it hits the boundary (0 or GAME_WIDTH/HEIGHT)
        if x < 0 or x >= GAME_WIDTH or y < 0 or y >= GAME_HEIGHT:
            return True

            # Self-collision (Applies to both modes)
    for body_part in current_snake.coordinates[1:]:
        if x == body_part[0] and y == body_part[1]:
            return True

    return False


def check_inter_snake_collision(s1, s2):
    """Checks if the head of one snake hits any part of the other."""
    head1 = s1.coordinates[0]
    head2 = s2.coordinates[0]

    # Check if snake 1 head hits snake 2 body or head
    if head1 in s2.coordinates:
        return True

    # Check if snake 2 head hits snake 1 body or head
    if head2 in s1.coordinates:
        return True

    return False


# --- UI and Game Flow Functions ---

def create_wall():
    """Draws a muddy brown border around the canvas (2P mode)."""

    # Draw the boundary rectangle with a thick brown outline
    canvas.create_rectangle(0, 0, GAME_WIDTH, GAME_HEIGHT,
                            outline=WALL_COLOR, width=SPACE_SIZE, tags="wall")

    # Fill the play area in the center with the background color
    canvas.create_rectangle(SPACE_SIZE // 2, SPACE_SIZE // 2,
                            GAME_WIDTH - SPACE_SIZE // 2, GAME_HEIGHT - SPACE_SIZE // 2,
                            fill=BACKGROUND_COLOR, outline="", tags="play_area")

    # Ensure the background is on top of the wall outline
    canvas.tag_lower("wall")


def update_score_label():
    """Updates the score label based on the current game mode."""
    if game_mode == "two":
        label.config(text="P1 (Green): {} | P2 (Blue): {}".format(score1, score2))
    else:
        label.config(text="Score: {}".format(score1))


def clear_canvas_and_reset_state():
    """Clears the canvas and resets all core game variables."""
    global score1, score2, direction1, direction2, game_running, snake1, snake2, food, pause_id

    canvas.delete(ALL)

    # Cancel any pending next_turn call
    if pause_id is not None:
        try:
            window.after_cancel(pause_id)
        except ValueError:
            pass

    score1 = 0
    score2 = 0
    direction1 = 'down'
    direction2 = 'up'
    game_running = False
    snake1 = None
    snake2 = None
    food = None


def initialize_game(mode):
    """Sets up the game environment for the selected mode."""
    global game_mode, snake1, snake2, food, direction1, direction2, initial_screen_widgets

    # Set initial directions for a clean restart
    direction1 = 'down'
    direction2 = 'up'

    game_mode = mode
    clear_canvas_and_reset_state()

    # Hide initial screen widgets
    for widget in initial_screen_widgets:
        widget.destroy()
    initial_screen_widgets = []

    # Draw the wall ONLY for 2P mode
    if mode == "two":
        create_wall()

    # Initialize snakes and food
    start_x_p1 = SPACE_SIZE * 5
    start_y_p1 = SPACE_SIZE * 5

    # Snake 1 is always present (Green, WASD)
    # Passed current direction to constructor for correct staggering
    snake1 = Snake(SNAKE1_COLOR, start_x_p1, start_y_p1, "snake1", direction1)

    if mode == "two":
        # Snake 2 starts on the opposite side, moving up
        start_x_p2 = GAME_WIDTH - SPACE_SIZE * 6
        start_y_p2 = GAME_HEIGHT - SPACE_SIZE * 6
        # Passed current direction to constructor for correct staggering
        snake2 = Snake(SNAKE2_COLOR, start_x_p2, start_y_p2, "snake2", direction2)

    food = Food()

    update_score_label()
    setup_bindings(mode)

    # --- FIX: Give focus to the window/canvas when the game starts ---
    # This ensures that key presses are registered immediately without requiring a click.
    window.focus_force()
    canvas.focus_set()
    # -----------------------------------------------------------------

    game_running = True
    next_turn()


def setup_bindings(mode):
    """Sets up or removes key bindings based on the game mode."""

    # Clear all bindings first
    for key in ['<Up>', '<Down>', '<Left>', '<Right>', 'w', 'W', 's', 'S', 'a', 'A', 'd', 'D', '<space>', '<r>']:
        window.unbind(key)

    # Always bind Pause and Restart/Menu
    window.bind('<space>', pause_game)
    window.bind('<r>', restart_game_event)

    # Snake 1 (Green) Bindings (W, A, S, D) - Used in both modes
    window.bind('w', lambda event: change_direction(event, 1))
    window.bind('s', lambda event: change_direction(event, 1))
    window.bind('a', lambda event: change_direction(event, 1))
    window.bind('d', lambda event: change_direction(event, 1))

    if mode == "two":
        # Snake 2 (Blue) Bindings (Arrow Keys)
        window.bind('<Up>', lambda event: change_direction(event, 2))
        window.bind('<Down>', lambda event: change_direction(event, 2))
        window.bind('<Left>', lambda event: change_direction(event, 2))
        window.bind('<Right>', lambda event: change_direction(event, 2))


def pause_game(event=None):
    """Toggles the game's running state (Pause/Resume)."""
    global game_running, pause_id

    if game_mode is None or canvas.find_withtag("gameover"):
        return

    if game_running:
        # Pause the game: cancel the next scheduled event
        window.after_cancel(pause_id)
        game_running = False
        canvas.create_text(GAME_WIDTH / 2, GAME_HEIGHT / 2,
                           font=('consolas', 70), text="PAUSED", fill="white", tags="pause_screen")
    else:
        # Resume the game: remove pause screen and call next_turn
        canvas.delete("pause_screen")
        game_running = True
        next_turn()


def restart_game_event(event=None):
    """Handles the R key press to return to the menu."""
    show_initial_screen()


def show_initial_screen():
    """Displays the game mode selection screen."""
    global initial_screen_widgets

    clear_canvas_and_reset_state()

    canvas.create_text(GAME_WIDTH / 2, GAME_HEIGHT / 2 - 150,
                       font=('consolas', 40, 'bold'), text="PYTHON SNAKE", fill="white", tags="title")

    # Create Tkinter buttons on the canvas using create_window

    btn_single = Button(canvas, text="1 Player (Warping)",
                        font=('consolas', 20), fg='black', bg=SNAKE1_COLOR,
                        command=lambda: initialize_game("single"), width=25, height=2,
                        relief=RAISED, bd=5)

    btn_two = Button(canvas, text="2 Player (Deadly Walls)",
                     font=('consolas', 20), fg='black', bg=SNAKE2_COLOR,
                     command=lambda: initialize_game("two"), width=25, height=2,
                     relief=RAISED, bd=5)

    canvas.create_window(GAME_WIDTH / 2, GAME_HEIGHT / 2, window=btn_single)
    canvas.create_window(GAME_WIDTH / 2, GAME_HEIGHT / 2 + 100, window=btn_two)

    # Store references to widgets to destroy them later
    initial_screen_widgets.append(btn_single)
    initial_screen_widgets.append(btn_two)


def game_over():
    """Displays the Game Over screen, determines winner in two-player mode."""
    global game_running, score1, score2

    game_running = False

    canvas.delete(ALL)  # Clear everything

    # --- Game Over Message ---
    canvas.create_text(GAME_WIDTH / 2, GAME_HEIGHT / 2 - 150,
                       font=('consolas', 50, 'bold'), text="GAME OVER", fill="#FF5555", tags="gameover")

    # --- Score and Winner Display ---
    if game_mode == "two":
        # Winner determination
        if score1 > score2:
            winner_text = "PLAYER 1 (GREEN) WINS!"
            p1_emotion, p2_emotion = '👑', '😭'
        elif score2 > score1:
            winner_text = "PLAYER 2 (BLUE) WINS!"
            p1_emotion, p2_emotion = '😭', '👑'
        else:
            winner_text = "IT'S A TIE!"
            p1_emotion, p2_emotion = '😐', '😐'

        # Winner Text
        canvas.create_text(GAME_WIDTH / 2, GAME_HEIGHT / 2 - 70,
                           font=('consolas', 30), text=winner_text, fill="white")

        # P1 Emotion (Left, Green)
        canvas.create_text(GAME_WIDTH / 4, GAME_HEIGHT / 2 + 50,
                           text=p1_emotion, font=('consolas', 100), fill=SNAKE1_COLOR)

        # P2 Emotion (Right, Blue)
        canvas.create_text(3 * GAME_WIDTH / 4, GAME_HEIGHT / 2 + 50,
                           text=p2_emotion, font=('consolas', 100), fill=SNAKE2_COLOR)

    else:  # Single Player Mode
        canvas.create_text(GAME_WIDTH / 2, GAME_HEIGHT / 2 - 70,
                           font=('consolas', 30), text=f"FINAL SCORE: {score1}", fill="white")

    # --- Restart Prompt ---
    canvas.create_text(GAME_WIDTH / 2, GAME_HEIGHT / 2 + 200,
                       font=('consolas', 20), text="Press R to return to Menu", fill="#AAAAAA", tags="restart_prompt")


# --- Main Window Setup ---

# Window Setup
window.title("Snake Game")
window.resizable(False, False)

# Score Label Setup
label = Label(window, text="Welcome! Choose a mode.", font=('consolas', 20), fg='white', bg=BACKGROUND_COLOR)
label.pack(fill='x')

# Game Canvas Setup
canvas = Canvas(window, bg=BACKGROUND_COLOR, height=GAME_HEIGHT, width=GAME_WIDTH, highlightthickness=0)
canvas.pack()

# Center the window
window.update()
window_width = window.winfo_width()
window_height = window.winfo_height()
screen_width = window.winfo_screenwidth()
screen_height = window.winfo_screenheight()

x = int((screen_width / 2) - (window_width / 2))
y = int((screen_height / 2) - (window_height / 2))
window.geometry(f"{window_width}x{window_height}+{x}+{y}")

# --- Game Start ---
# Initial setup to show the mode selection screen
show_initial_screen()

window.mainloop()
