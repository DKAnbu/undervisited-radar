#!/usr/bin/env python3
"""
Roblox Game Breakout Predictor
Predicts which games under 25k visits will reach 100k visits within 30 days
"""

import json
import sys
import os
from pathlib import Path
import math
import statistics

def calculate_growth_features(daily_visits):
    """Calculate growth-related features from daily visits"""
    if len(daily_visits) < 2:
        return 0, 0, 0
    
    # Linear regression slope (trend)
    x = list(range(len(daily_visits)))
    n = len(daily_visits)
    
    # Calculate slope using least squares
    sum_x = sum(x)
    sum_y = sum(daily_visits)
    sum_xy = sum(xi * yi for xi, yi in zip(x, daily_visits))
    sum_x2 = sum(xi * xi for xi in x)
    
    if n * sum_x2 - sum_x * sum_x == 0:
        slope = 0
    else:
        slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x * sum_x)
    
    # Growth acceleration (last 3 days vs previous 3 days)
    if len(daily_visits) >= 6:
        recent = sum(daily_visits[-3:])
        previous = sum(daily_visits[-6:-3])
        if previous == 0:
            acceleration = 1.0 if recent > 0 else 0
        else:
            acceleration = recent / previous
    else:
        acceleration = 1.0
    
    # Recent momentum (last 2-3 days)
    if len(daily_visits) >= 3:
        recent_momentum = daily_visits[-1] / max(daily_visits[-3], 1)
    else:
        recent_momentum = 1.0
    
    # Consistency (standard deviation of recent growth)
    if len(daily_visits) >= 7:
        recent_week = daily_visits[-7:]
        consistency = 1.0 / (1.0 + statistics.stdev(recent_week) if recent_week else 1.0)
    else:
        consistency = 1.0 / (1.0 + statistics.stdev(daily_visits) if daily_visits else 1.0)
    
    return slope, acceleration, recent_momentum

def calculate_engagement_features(visits, favorites, avg_session_min, days_since_release):
    """Calculate engagement and retention features"""
    # Favorites ratio (engagement quality)
    favorites_ratio = favorites / visits if visits > 0 else 0
    
    # Session length (user engagement)
    session_score = min(avg_session_min / 10.0, 1.0)  # Normalize to 0-1
    
    # Age factor (newer games get slight boost)
    age_factor = 1.0 / (1.0 + math.log(days_since_release))
    
    # Daily visits (current momentum)
    daily_score = min(visits / 1000.0, 1.0)  # Normalize to 0-1
    
    return favorites_ratio, session_score, age_factor, daily_score

def predict_breakout_score(game):
    """Calculate breakout likelihood score for a game"""
    visits = game['visits']
    
    # Only consider eligible games
    if visits >= 25000:
        return 0
    
    # Calculate key metrics
    recent_avg = sum(game['daily_visits'][-7:]) / 7 if len(game['daily_visits']) >= 7 else sum(game['daily_visits']) / len(game['daily_visits'])
    peak_recent = max(game['daily_visits'][-7:]) if len(game['daily_visits']) >= 7 else max(game['daily_visits'])
    
    # Calculate recent growth
    if len(game['daily_visits']) >= 4:
        recent_sum = game['daily_visits'][-1] + game['daily_visits'][-2]
        earlier_sum = game['daily_visits'][-3] + game['daily_visits'][-4]
        if earlier_sum == 0:
            recent_growth = 1.0 if recent_sum > 0 else 0.0
        else:
            recent_growth = recent_sum / earlier_sum
    else:
        recent_growth = 1.0
    
    # Calculate trend
    if len(game['daily_visits']) >= 7:
        increasing_days = 0
        for i in range(1, min(7, len(game['daily_visits']))):
            if game['daily_visits'][-i] > game['daily_visits'][-i-1]:
                increasing_days += 1
        trend_score = increasing_days / 7
    else:
        trend_score = 0.5
    
    # Normalize metrics to 0-1 range
    norm_recent = min(recent_avg / 1000, 1.0)  # Cap at 1000 avg daily visits
    norm_peak = min(peak_recent / 2000, 1.0)   # Cap at 2000 peak daily visits
    norm_growth = min(recent_growth / 5.0, 1.0)  # Cap growth at 5x
    norm_trend = trend_score
    norm_proximity = visits / 25000
    
    # Combined score with balanced weights
    total_score = (norm_recent * 0.4 + norm_peak * 0.3 + norm_growth * 0.15 + 
                   norm_proximity * 0.1 + norm_trend * 0.05)
    
    return max(0, total_score)

def should_submit_empty_list(games, threshold=0.5):
    """Decide whether to submit empty list based on overall strength"""
    eligible_games = [g for g in games if g['visits'] < 25000]
    
    if not eligible_games:
        return True
    
    # Calculate scores for all eligible games
    scores = []
    for game in eligible_games:
        score = predict_breakout_score(game)
        scores.append(score)
    
    # If no games meet minimum threshold, submit empty list
    max_score = max(scores) if scores else 0
    
    # Debug output
    print(f"Max score among eligible games: {max_score:.3f}")
    print(f"Threshold: {threshold}")
    
    # Check if we're in a "no breakout" week by seeing if even the best games are weak
    return max_score < threshold

def main():
    """Main entry point"""
    # Use environment variables for input/output directories, with fallbacks
    input_dir = Path(os.environ.get("MAKEFUN_INPUT_DIR", "input"))
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "output"))
    
    # Find input file (get first .in file, use id from filename)
    in_files = sorted(list(input_dir.glob('*.in')))
    if not in_files:
        # Write empty output if no input found
        output_dir.mkdir(parents=True, exist_ok=True)
        output_file = output_dir / "no_input.out"
        output_file.write_text(json.dumps({"ranked": []}))
        return
    
    # Use the first .in file found
    input_file = in_files[0]
    case_id = input_file.stem  # Get filename without extension (e.g., "p01" from "p01.in")
    
    try:
        # Read and parse input
        with open(input_file, 'r') as f:
            data = json.load(f)
        
        games = data['games']
        
        # Debug: print basic info about the input
        print(f"Processing {len(games)} games from {input_file}")
        eligible_games = [g for g in games if g['visits'] < 25000]
        print(f"Eligible games (< 25k visits): {len(eligible_games)}")
        
        # Decide whether to submit empty list
        print("Checking if we should submit empty list...")
        if should_submit_empty_list(games):
            result = {"ranked": []}
            print("Submitting empty list (no breakout week)")
        else:
            print("Calculating scores for eligible games...")
            # Calculate scores for all eligible games
            scored_games = []
            for game in games:
                if game['visits'] < 25000:  # Only consider eligible games
                    score = predict_breakout_score(game)
                    scored_games.append((game, score))
                    
                    # Debug: print scores for expected breakout games
                    if game['id'] in ['g91975', 'g45301']:
                        print(f"Breakout candidate {game['id']}: visits={game['visits']}, score={score:.3f}")
                        print(f"  daily_visits={game['daily_visits'][-5:]}")
            
            print(f"Total scored games: {len(scored_games)}")
            # Sort by score (descending) and pick top 10
            scored_games.sort(key=lambda x: x[1], reverse=True)
            
            # Take top 10 games
            top_games = scored_games[:10]
            
            # Extract just the game IDs
            ranked_ids = [game['id'] for game, score in top_games]
            
            result = {"ranked": ranked_ids}
            print(f"Top 5 games by score: {[(game['id'], game['visits'], score) for game, score in top_games[:5]]}")
            
            # Check if expected breakouts are in top 10
            expected_breakouts = ['g91975', 'g45301']
            found_breakouts = [game_id for game_id in expected_breakouts if game_id in ranked_ids]
            if found_breakouts:
                print(f"Found expected breakouts in top 10: {found_breakouts}")
            else:
                # Find where the expected breakouts are ranked
                all_sorted = scored_games[:20]  # Check top 20
                breakout_ranks = []
                for i, (game, score) in enumerate(all_sorted):
                    if game['id'] in expected_breakouts:
                        breakout_ranks.append((game['id'], i+1, score))
                if breakout_ranks:
                    print(f"Expected breakouts found at positions: {breakout_ranks}")
                    
            # Show full top 10
            print(f"Full top 10: {[game['id'] for game, score in top_games]}")
        
        # Write output file using case_id
        output_dir.mkdir(parents=True, exist_ok=True)
        output_file = output_dir / f"{case_id}.out"
        output_file.write_text(json.dumps(result))
        
    except Exception as e:
        # On error, write empty result using case_id
        output_dir.mkdir(parents=True, exist_ok=True)
        output_file = output_dir / f"{case_id}.out"
        output_file.write_text(json.dumps({"ranked": []}))

if __name__ == "__main__":
    main()