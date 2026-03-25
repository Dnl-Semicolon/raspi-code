import pygame
import random
import sys

pygame.init()
W, H = 600, 400
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("Snake Game")
clock = pygame.time.Clock()

# Colors
BLACK = (0, 0, 0)
GREEN = (0, 255, 0)
RED = (255, 0, 0)

#test
# Game variables
SIZE = 20
snake = [(W//2, H//2)]
direction = (SIZE, 0)
food = (random.randint(0, W//SIZE-1)*SIZE, random.randint(0, H//SIZE-1)*SIZE)
score = 0

def draw_rect(pos, color):
    pygame.draw.rect(screen, color, (*pos, SIZE, SIZE))

def game_over():
    font = pygame.font.Font(None, 36)
    text = font.render(f"Game Over! Score: {score}", True, RED)
    restart_text = pygame.font.Font(None, 24).render("Press SPACE to restart or close window to quit", True, RED)
    screen.blit(text, (W//2 - text.get_width()//2, H//2 - 20))
    screen.blit(restart_text, (W//2 - restart_text.get_width()//2, H//2 + 20))
    pygame.display.flip()
    
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                return True
        clock.tick(60)

# Game loop
while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_UP and direction != (0, SIZE):
                direction = (0, -SIZE)
            elif event.key == pygame.K_DOWN and direction != (0, -SIZE):
                direction = (0, SIZE)
            elif event.key == pygame.K_LEFT and direction != (SIZE, 0):
                direction = (-SIZE, 0)
            elif event.key == pygame.K_RIGHT and direction != (-SIZE, 0):
                direction = (SIZE, 0)

    # Move snake
    head = (snake[0][0] + direction[0], snake[0][1] + direction[1])
    
    # Check collisions
    if (head[0] < 0 or head[0] >= W or head[1] < 0 or head[1] >= H or head in snake):
        if game_over():
            # Restart game
            snake = [(W//2, H//2)]
            direction = (SIZE, 0)
            food = (random.randint(0, W//SIZE-1)*SIZE, random.randint(0, H//SIZE-1)*SIZE)
            score = 0
            continue
    
    snake.insert(0, head)
    
    # Check food
    if head == food:
        score += 1
        food = (random.randint(0, W//SIZE-1)*SIZE, random.randint(0, H//SIZE-1)*SIZE)
    else:
        snake.pop()
    
    # Draw everything
    screen.fill(BLACK)
    for segment in snake:
        draw_rect(segment, GREEN)
    draw_rect(food, RED)
    
    # Show score
    font = pygame.font.Font(None, 24)
    text = font.render(f"Score: {score}", True, GREEN)
    screen.blit(text, (10, 10))
    
    pygame.display.flip()
    clock.tick(6)