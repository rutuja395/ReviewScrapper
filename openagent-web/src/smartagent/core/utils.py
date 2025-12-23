"""Utility functions for Smart Agent."""

import asyncio
import random
import math
from typing import Tuple, List


async def random_delay(min_ms: int = 100, max_ms: int = 500) -> None:
    """Add random delay to mimic human behavior.
    
    Args:
        min_ms: Minimum delay in milliseconds
        max_ms: Maximum delay in milliseconds
    """
    delay = random.uniform(min_ms, max_ms) / 1000
    await asyncio.sleep(delay)


def bezier_curve(start: Tuple[float, float], end: Tuple[float, float], steps: int = 20) -> List[Tuple[int, int]]:
    """Generate Bezier curve points for natural mouse movement.
    
    Args:
        start: Starting (x, y) coordinates
        end: Ending (x, y) coordinates
        steps: Number of intermediate points
        
    Returns:
        List of (x, y) coordinate tuples
    """
    x0, y0 = start
    x3, y3 = end
    
    # Random control points
    x1 = x0 + random.uniform(0.2, 0.4) * (x3 - x0)
    y1 = y0 + random.uniform(-0.2, 0.2) * abs(y3 - y0)
    x2 = x0 + random.uniform(0.6, 0.8) * (x3 - x0)
    y2 = y0 + random.uniform(-0.2, 0.2) * abs(y3 - y0)
    
    points = []
    for i in range(steps + 1):
        t = i / steps
        # Cubic Bezier formula
        x = (1-t)**3 * x0 + 3*(1-t)**2*t * x1 + 3*(1-t)*t**2 * x2 + t**3 * x3
        y = (1-t)**3 * y0 + 3*(1-t)**2*t * y1 + 3*(1-t)*t**2 * y2 + t**3 * y3
        points.append((int(x), int(y)))
    
    return points


async def bezier_mouse_move(page, start: Tuple[float, float], end: Tuple[float, float]) -> None:
    """Move mouse along Bezier curve.
    
    Args:
        page: Playwright page object
        start: Starting coordinates
        end: Ending coordinates
    """
    points = bezier_curve(start, end)
    for x, y in points:
        await page.mouse.move(x, y)
        await asyncio.sleep(random.uniform(0.001, 0.003))
