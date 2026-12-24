"""Main CLI entry point."""

import argparse
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from agent.config import load_config
from agent.logger import WorkoutLogger
from agent.planner import WorkoutPlanner
from agent.llm import WorkoutLLM
from tools.core import save_workout, get_history, build_plan


def cmd_log(args):
    """Interactive workout logging."""
    print("\n📝 Log a Workout")
    print("Example: 'Bench press: 5 sets of 5 reps at 100kg, RPE 8, felt strong'")
    print("Type 'done' when finished.\n")
    
    try:
        config = load_config()
        llm = WorkoutLLM()
        logger = WorkoutLogger()
        
        while True:
            user_input = input("→ ").strip()
            
            if user_input.lower() == "done":
                print("✅ Workout logged!")
                break
            
            if not user_input:
                continue
            
            # Safety check
            is_safe, concern = llm.check_safety(user_input)
            if not is_safe:
                print(f"⚠️  {concern}")
                print("Please consult a professional before continuing.")
                continue
            
            # Parse workout
            print("⏳ Parsing your workout...")
            parsed = llm.parse_workout_log(user_input)
            
            if parsed.get("needs_review"):
                print(f"Response: {parsed['raw']}")
                confirm = input("Continue? (y/n): ").strip().lower()
                if confirm != "y":
                    continue
            
            # Save to log
            if save_workout(
                exercise=parsed.get("exercise", "Unknown"),
                sets=parsed.get("sets", 3),
                reps=parsed.get("reps", 8),
                weight_kg=parsed.get("weight_kg", 0),
                rpe=parsed.get("rpe", 7),
                notes=parsed.get("notes", "")
            ):
                print("✅ Logged!")
            else:
                print("❌ Error logging workout")
    
    except FileNotFoundError as e:
        print(f"❌ {e}")
        print("Run: cp config/config.example.yaml config/config.yaml")


def cmd_plan(args):
    """Generate weekly workout plan."""
    try:
        config = load_config()
        
        print("\n📋 Generating your weekly plan...\n")
        plan_text = build_plan(config.__dict__)
        print(plan_text)
        
    except FileNotFoundError as e:
        print(f"❌ {e}")


def cmd_history(args):
    """Show recent workout history."""
    exercise = args.exercise if hasattr(args, 'exercise') else None
    limit = args.limit if hasattr(args, 'limit') else 10
    
    history = get_history(exercise=exercise, limit=limit)
    
    if not history:
        print("No workouts found.")
        return
    
    print(f"\n📊 Recent Workouts ({len(history)})\n")
    
    for w in history:
        print(f"{w['date']} | {w['exercise']}")
        print(f"  {w['sets']}×{w['reps']} @ {w['weight_kg']}kg | RPE {w['rpe']}")
        if w['notes']:
            print(f"  Notes: {w['notes']}")
        print()


def cmd_progress(args):
    """Check progression readiness."""
    exercise = args.exercise
    
    logger = WorkoutLogger()
    history = logger.get_exercise_history(exercise, limit=5)
    
    if not history:
        print(f"❌ No history for {exercise}")
        return
    
    print(f"\n📈 {exercise} Progress Check\n")
    
    for w in history:
        print(f"{w.date} | {w.sets}×{w.reps} @ {w.weight_kg}kg | RPE {w.rpe}")
    
    if logger.should_progress(exercise):
        print(f"\n✅ Ready to progress! Increase weight by 2.5kg")
    else:
        print(f"\n⏳ Not quite ready yet. Keep building RPE.")


def main():
    parser = argparse.ArgumentParser(
        description="Workout AI Agent - Your personal fitness planner"
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Commands")
    
    # Log command
    subparsers.add_parser("log", help="Log a new workout")
    
    # Plan command
    subparsers.add_parser("plan", help="Get next week's workout plan")
    
    # History command
    history_parser = subparsers.add_parser("history", help="Show recent workouts")
    history_parser.add_argument("--exercise", help="Filter by exercise")
    history_parser.add_argument("--limit", type=int, default=10, help="Number of records")
    
    # Progress command
    progress_parser = subparsers.add_parser("progress", help="Check progression readiness")
    progress_parser.add_argument("exercise", help="Exercise name")
    
    args = parser.parse_args()
    
    if args.command == "log":
        cmd_log(args)
    elif args.command == "plan":
        cmd_plan(args)
    elif args.command == "history":
        cmd_history(args)
    elif args.command == "progress":
        cmd_progress(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
