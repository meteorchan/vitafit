"""
Seed the database with sample health data (foods and exercises).
Usage: python manage.py seed_data
"""
from django.core.management.base import BaseCommand
from health.models import FoodCategory, ExerciseCategory, Food, Exercise


FOOD_CATEGORIES = [
    {"name": "Breakfast", "description": "Healthy morning meals to start your day"},
    {"name": "Lunch", "description": "Nutritious midday meals"},
    {"name": "Dinner", "description": "Light and healthy evening meals"},
    {"name": "Snacks", "description": "Healthy snacks between meals"},
    {"name": "Smoothies & Drinks", "description": "Nutritious beverages and smoothies"},
    {"name": "Salads & Bowls", "description": "Fresh salads and grain bowls"},
]

EXERCISE_CATEGORIES = [
    {"name": "Cardio", "description": "Cardiovascular endurance exercises"},
    {"name": "Strength", "description": "Resistance and weight training"},
    {"name": "Flexibility", "description": "Stretching and mobility work"},
    {"name": "HIIT", "description": "High-intensity interval training"},
    {"name": "Low-Impact", "description": "Joint-friendly exercises"},
    {"name": "Core", "description": "Core strength and stability"},
]

FOODS = [
    {
        "name": "Avocado Toast",
        "category": "Breakfast",
        "description": "Whole grain sourdough topped with smashed avocado, lemon zest, red pepper flakes, and poached eggs. Rich in healthy fats and complex carbohydrates.",
        "ingredients": "sourdough bread, avocado, eggs, lemon, red pepper flakes, olive oil, salt, pepper",
        "meal_time": "breakfast",
        "calories": 320, "protein_g": 12.0, "carbs_g": 28.0, "fat_g": 18.0, "fiber_g": 7.0,
        "serving_size": "2 slices + 1 egg",
        "diet_tags": "vegetarian,dairy_free",
        "goal_tags": "weight_loss,energy",
    },
    {
        "name": "Grilled Salmon with Broccoli",
        "category": "Dinner",
        "description": "Wild-caught Atlantic salmon fillet grilled with lemon and herbs, served with steamed broccoli and quinoa. Packed with omega-3 fatty acids and lean protein.",
        "ingredients": "salmon fillet, broccoli, quinoa, lemon, garlic, olive oil, dill, salt, pepper",
        "meal_time": "dinner",
        "calories": 450, "protein_g": 42.0, "carbs_g": 28.0, "fat_g": 16.0, "fiber_g": 5.0,
        "serving_size": "200g salmon + 1 cup broccoli",
        "diet_tags": "gluten_free,dairy_free",
        "goal_tags": "muscle_gain,weight_loss",
    },
    {
        "name": "Buddha Bowl",
        "category": "Salads & Bowls",
        "description": "A nourishing bowl of quinoa, roasted sweet potato, chickpeas, kale, cucumber, and tahini dressing. Completely plant-based and fiber-rich.",
        "ingredients": "quinoa, sweet potato, chickpeas, kale, cucumber, tahini, lemon, garlic, olive oil",
        "meal_time": "lunch",
        "calories": 380, "protein_g": 18.0, "carbs_g": 52.0, "fat_g": 11.0, "fiber_g": 10.0,
        "serving_size": "1 large bowl",
        "diet_tags": "vegan,vegetarian,gluten_free,dairy_free",
        "goal_tags": "weight_loss,energy,endurance",
    },
    {
        "name": "Greek Yogurt Parfait",
        "category": "Snacks",
        "description": "Layers of creamy low-fat Greek yogurt, mixed berries, granola, and a drizzle of honey. High in protein and probiotics.",
        "ingredients": "Greek yogurt, blueberries, strawberries, granola, honey, chia seeds",
        "meal_time": "snack",
        "calories": 210, "protein_g": 15.0, "carbs_g": 30.0, "fat_g": 5.0, "fiber_g": 3.0,
        "serving_size": "1 cup",
        "diet_tags": "vegetarian,gluten_free",
        "goal_tags": "muscle_gain,energy",
    },
    {
        "name": "Veggie Stir-Fry with Tofu",
        "category": "Dinner",
        "description": "Colorful mixed vegetables stir-fried in a ginger soy sauce with firm tofu. Quick, nutritious, and packed with antioxidants.",
        "ingredients": "tofu, bell peppers, broccoli, carrots, snap peas, ginger, soy sauce, sesame oil, garlic",
        "meal_time": "dinner",
        "calories": 290, "protein_g": 18.0, "carbs_g": 24.0, "fat_g": 12.0, "fiber_g": 6.0,
        "serving_size": "1 plate",
        "diet_tags": "vegan,vegetarian,dairy_free",
        "goal_tags": "weight_loss,energy",
    },
    {
        "name": "Egg White Omelette",
        "category": "Breakfast",
        "description": "Fluffy egg white omelette filled with fresh spinach, roasted peppers, and crumbled feta cheese. High protein, low calorie breakfast.",
        "ingredients": "egg whites, spinach, roasted peppers, feta cheese, olive oil, salt, pepper, herbs",
        "meal_time": "breakfast",
        "calories": 185, "protein_g": 24.0, "carbs_g": 5.0, "fat_g": 8.0, "fiber_g": 1.5,
        "serving_size": "3-egg white omelette",
        "diet_tags": "vegetarian,gluten_free,low_carb",
        "goal_tags": "muscle_gain,weight_loss",
    },
    {
        "name": "Berry Green Smoothie",
        "category": "Smoothies & Drinks",
        "description": "A vibrant blend of mixed berries, banana, fresh spinach, almond milk, and chia seeds. Loaded with antioxidants and natural energy.",
        "ingredients": "blueberries, banana, spinach, almond milk, chia seeds, protein powder, honey",
        "meal_time": "snack",
        "calories": 180, "protein_g": 10.0, "carbs_g": 30.0, "fat_g": 4.0, "fiber_g": 5.0,
        "serving_size": "1 large glass (400ml)",
        "diet_tags": "vegan,vegetarian,gluten_free,dairy_free",
        "goal_tags": "energy,endurance,weight_loss",
    },
    {
        "name": "Turkey Lettuce Wraps",
        "category": "Lunch",
        "description": "Seasoned lean ground turkey served in crisp butter lettuce cups with avocado salsa, lime, and cilantro. Low-carb and protein-packed.",
        "ingredients": "ground turkey, butter lettuce, avocado, tomato, lime, cilantro, cumin, garlic, onion",
        "meal_time": "lunch",
        "calories": 265, "protein_g": 32.0, "carbs_g": 10.0, "fat_g": 11.0, "fiber_g": 4.0,
        "serving_size": "3 wraps",
        "diet_tags": "gluten_free,dairy_free,low_carb",
        "goal_tags": "muscle_gain,weight_loss",
    },
    {
        "name": "Overnight Oats",
        "category": "Breakfast",
        "description": "Rolled oats soaked overnight in almond milk with chia seeds, cinnamon, and topped with fresh fruit and almond butter.",
        "ingredients": "rolled oats, almond milk, chia seeds, cinnamon, maple syrup, banana, almond butter",
        "meal_time": "breakfast",
        "calories": 340, "protein_g": 10.0, "carbs_g": 50.0, "fat_g": 12.0, "fiber_g": 8.0,
        "serving_size": "1 jar",
        "diet_tags": "vegan,vegetarian,dairy_free",
        "goal_tags": "energy,endurance",
    },
    {
        "name": "Tuna Nicoise Salad",
        "category": "Salads & Bowls",
        "description": "Classic Nicoise salad with seared tuna, green beans, hard-boiled eggs, olives, and a light Dijon vinaigrette.",
        "ingredients": "tuna steak, green beans, eggs, olives, cherry tomatoes, Dijon mustard, olive oil, lemon",
        "meal_time": "lunch",
        "calories": 380, "protein_g": 40.0, "carbs_g": 15.0, "fat_g": 18.0, "fiber_g": 4.0,
        "serving_size": "1 plate",
        "diet_tags": "gluten_free,dairy_free,low_carb",
        "goal_tags": "muscle_gain,weight_loss",
    },
    {
        "name": "Lentil Soup",
        "category": "Lunch",
        "description": "Hearty red lentil soup with cumin, turmeric, ginger, and spinach. A comforting, fiber-rich, anti-inflammatory meal.",
        "ingredients": "red lentils, spinach, tomatoes, cumin, turmeric, ginger, garlic, onion, olive oil, vegetable broth",
        "meal_time": "lunch",
        "calories": 250, "protein_g": 14.0, "carbs_g": 38.0, "fat_g": 5.0, "fiber_g": 12.0,
        "serving_size": "1 large bowl",
        "diet_tags": "vegan,vegetarian,gluten_free,dairy_free",
        "goal_tags": "weight_loss,energy,stress_relief",
    },
    {
        "name": "Chia Pudding",
        "category": "Snacks",
        "description": "Creamy chia seed pudding made with coconut milk, topped with mango and toasted coconut flakes. Rich in omega-3s and fiber.",
        "ingredients": "chia seeds, coconut milk, maple syrup, vanilla, mango, toasted coconut",
        "meal_time": "snack",
        "calories": 200, "protein_g": 6.0, "carbs_g": 22.0, "fat_g": 11.0, "fiber_g": 9.0,
        "serving_size": "1 cup",
        "diet_tags": "vegan,vegetarian,gluten_free,dairy_free",
        "goal_tags": "weight_loss,energy",
    },
]

EXERCISES = [
    {
        "name": "Morning Yoga Flow",
        "category": "Flexibility",
        "description": "A gentle 30-minute morning yoga sequence targeting full-body flexibility, balance, and mindfulness. Perfect for all levels.",
        "instructions": "1. Start in child's pose (2 min)\n2. Cat-cow stretch (2 min)\n3. Downward dog (3 min)\n4. Warrior I & II (8 min)\n5. Tree pose (5 min)\n6. Seated forward fold (5 min)\n7. Savasana (5 min)",
        "level": "beginner",
        "duration_minutes": 30, "calories_burned": 120,
        "muscles_targeted": "full body, hips, hamstrings, shoulders",
        "equipment_needed": "yoga mat",
        "goal_tags": "flexibility,stress_relief,energy",
    },
    {
        "name": "Interval Running",
        "category": "Cardio",
        "description": "A 25-minute interval running session alternating high-intensity sprints with active recovery jogs. Excellent for fat burning and cardiovascular fitness.",
        "instructions": "1. 5 min warm-up jog\n2. 8 rounds of: 2 min fast run + 1 min easy jog\n3. 4 min cool-down walk",
        "level": "intermediate",
        "duration_minutes": 25, "calories_burned": 320,
        "muscles_targeted": "legs, glutes, cardiovascular system",
        "equipment_needed": "running shoes",
        "goal_tags": "weight_loss,endurance,energy",
    },
    {
        "name": "Full-Body Strength Training",
        "category": "Strength",
        "description": "A comprehensive 45-minute strength session covering all major muscle groups using compound lifts. Builds muscle and boosts metabolism.",
        "instructions": "1. Barbell squats 4x8\n2. Deadlifts 3x6\n3. Push press 3x10\n4. Bent-over rows 4x8\n5. Romanian deadlifts 3x10\n6. Plank holds 3x45s",
        "level": "intermediate",
        "duration_minutes": 45, "calories_burned": 280,
        "muscles_targeted": "quads, hamstrings, glutes, back, shoulders, core",
        "equipment_needed": "barbell, dumbbells, squat rack",
        "goal_tags": "muscle_gain,endurance",
    },
    {
        "name": "Cycling Sprint Session",
        "category": "HIIT",
        "description": "A 20-minute high-intensity Tabata cycling session. 20 seconds of maximum effort followed by 10 seconds rest for 8 rounds.",
        "instructions": "1. 5 min warm-up easy cycling\n2. Tabata: 8 rounds × (20s max sprint + 10s rest)\n3. 1 min recovery\n4. Repeat Tabata block 2 more times\n5. 3 min cool-down",
        "level": "advanced",
        "duration_minutes": 20, "calories_burned": 280,
        "muscles_targeted": "quads, hamstrings, glutes, cardiovascular system",
        "equipment_needed": "stationary bike or bicycle",
        "goal_tags": "weight_loss,endurance,energy",
    },
    {
        "name": "HIIT Bodyweight Blast",
        "category": "HIIT",
        "description": "A 30-minute no-equipment HIIT workout featuring burpees, jump squats, mountain climbers, and plank variations. Maximum fat burn with no gym required.",
        "instructions": "Circuit (repeat 4x):\n1. Burpees x10\n2. Jump squats x15\n3. Mountain climbers x20\n4. Plank shoulder taps x20\n5. High knees x30s\nRest 90s between circuits",
        "level": "intermediate",
        "duration_minutes": 30, "calories_burned": 300,
        "muscles_targeted": "full body, core, legs, cardiovascular",
        "equipment_needed": "None",
        "goal_tags": "weight_loss,endurance,muscle_gain",
    },
    {
        "name": "Swimming Laps",
        "category": "Low-Impact",
        "description": "A 40-minute swimming session alternating freestyle and backstroke. Joint-friendly, full-body cardiovascular exercise.",
        "instructions": "1. 200m warm-up freestyle\n2. 4x100m freestyle @ 70% effort\n3. 4x50m backstroke\n4. 4x25m fast freestyle\n5. 100m cool-down easy",
        "level": "beginner",
        "duration_minutes": 40, "calories_burned": 350,
        "muscles_targeted": "full body, shoulders, back, core, legs",
        "equipment_needed": "swimming pool, goggles, swim cap",
        "goal_tags": "endurance,flexibility,weight_loss,stress_relief",
    },
    {
        "name": "Core Power Circuit",
        "category": "Core",
        "description": "A focused 20-minute core circuit targeting deep abdominal muscles, obliques, and lower back. Builds stability and reduces injury risk.",
        "instructions": "3 rounds of:\n1. Plank 45s\n2. Dead bugs 12 reps\n3. Russian twists 20 reps\n4. Hollow body hold 30s\n5. Side plank 30s each\n6. Bicycle crunches 20 reps\nRest 60s between rounds",
        "level": "beginner",
        "duration_minutes": 20, "calories_burned": 150,
        "muscles_targeted": "abs, obliques, lower back, hip flexors",
        "equipment_needed": "yoga mat",
        "goal_tags": "weight_loss,flexibility,muscle_gain",
    },
    {
        "name": "Shadow Boxing",
        "category": "Cardio",
        "description": "A dynamic 30-minute shadow boxing session combining jab-cross-hook combinations with footwork drills and conditioning rounds. Improves agility and burns calories.",
        "instructions": "1. 3 min warm-up shuffle\n2. 3x3min jab-cross combos\n3. 2x3min hook-uppercut combos\n4. 2x2min footwork drills\n5. 1x3min all-out freestyle\n6. 2 min cool-down",
        "level": "intermediate",
        "duration_minutes": 30, "calories_burned": 280,
        "muscles_targeted": "shoulders, arms, core, legs, cardiovascular",
        "equipment_needed": "None (boxing gloves optional)",
        "goal_tags": "weight_loss,endurance,stress_relief,energy",
    },
    {
        "name": "Pilates Mat Class",
        "category": "Flexibility",
        "description": "A 45-minute guided Pilates mat session focusing on the powerhouse (core, glutes, back), improving posture and building lean muscle.",
        "instructions": "1. Hundred warm-up\n2. Roll-up series\n3. Leg circles\n4. Rolling like a ball\n5. Series of five\n6. Spine stretch\n7. Swan dive\n8. Saw stretch\n9. Side kick series\n10. Teaser",
        "level": "beginner",
        "duration_minutes": 45, "calories_burned": 180,
        "muscles_targeted": "core, glutes, inner thighs, back, shoulders",
        "equipment_needed": "yoga mat",
        "goal_tags": "flexibility,stress_relief,weight_loss,muscle_gain",
    },
    {
        "name": "Pull-Up & Push-Up Superset",
        "category": "Strength",
        "description": "A 35-minute upper body strength session using pull-ups and push-up variations to build back, chest, and arm strength.",
        "instructions": "5 rounds:\n1. Pull-ups to failure\n2. Wide push-ups x15\n3. Diamond push-ups x12\n4. Chin-ups x8\n5. Pike push-ups x12\nRest 2 min between rounds",
        "level": "advanced",
        "duration_minutes": 35, "calories_burned": 240,
        "muscles_targeted": "back, chest, biceps, triceps, shoulders",
        "equipment_needed": "pull-up bar",
        "goal_tags": "muscle_gain,endurance",
    },
]


class Command(BaseCommand):
    help = "Seed the database with sample health data"

    def handle(self, *args, **options):
        self.stdout.write("Seeding food categories...")
        food_cat_map = {}
        for fc in FOOD_CATEGORIES:
            obj, created = FoodCategory.objects.get_or_create(name=fc["name"], defaults=fc)
            food_cat_map[fc["name"]] = obj
            if created:
                self.stdout.write(f"  Created food category: {fc['name']}")

        self.stdout.write("Seeding exercise categories...")
        ex_cat_map = {}
        for ec in EXERCISE_CATEGORIES:
            obj, created = ExerciseCategory.objects.get_or_create(name=ec["name"], defaults=ec)
            ex_cat_map[ec["name"]] = obj
            if created:
                self.stdout.write(f"  Created exercise category: {ec['name']}")

        self.stdout.write("Seeding foods...")
        for f in FOODS:
            cat_name = f.pop("category")
            cat = food_cat_map.get(cat_name)
            if cat:
                obj, created = Food.objects.get_or_create(name=f["name"], defaults={**f, "category": cat})
                if created:
                    self.stdout.write(f"  Created food: {f['name']}")
            f["category"] = cat_name  # restore

        self.stdout.write("Seeding exercises...")
        for e in EXERCISES:
            cat_name = e.pop("category")
            cat = ex_cat_map.get(cat_name)
            if cat:
                obj, created = Exercise.objects.get_or_create(name=e["name"], defaults={**e, "category": cat})
                if created:
                    self.stdout.write(f"  Created exercise: {e['name']}")
            e["category"] = cat_name

        self.stdout.write(self.style.SUCCESS("Done! Database seeded successfully."))
        self.stdout.write("Next step: python manage.py train_recommender")
