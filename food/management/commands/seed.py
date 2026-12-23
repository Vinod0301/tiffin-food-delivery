import os
from django.contrib.auth.models import User
from django.db import transaction
from django.core.management.base import BaseCommand
from food.models import Restaurant, Dish

CATS = ['Starters', 'Main course', 'Desserts', 'Drinks']
MENUS = {'North Indian': ['Samosa,Paneer tikka,Pakora,Aloo tikki,Kebab,Chicken tikka,Chaat,Papadum,Dahi vada,Seekh kebab', 'Butter chicken,Dal makhani,Palak paneer,Chole bhature,Rajma,Biryani,Rogan josh,Malai kofta,Kadai paneer,Naan', 'Gulab jamun,Jalebi,Kheer,Rasmalai,Rasgulla,Kulfi,Gajar ka halwa,Barfi,Rabri,Laddu', 'Lassi,Masala chai,Chaas,Thandai,Nimbu pani,Aam panna,Jaljeera,Falooda,Badam milk,Kahwah'], 'South Indian': ['Vada,Medu vada,Chicken 65,Bonda (snack),Murukku,Banana chips,Punugulu,Paniyaram,Gobi manchurian,Mirchi bajji', 'Masala dosa,Idli,Uttapam,Upma,Appam,Puttu,Lemon rice,Curd rice,Hyderabadi biryani,Bisi bele bath', 'Payasam,Mysore pak,Kesari bat,Unniyappam,Adhirasam,Ariselu,Double ka meetha,Qubani ka meetha,Obbattu,Ada pradhaman', 'Indian filter coffee,Masala chai,Sambharam,Panakam,Jigarthanda,Nannari sharbat,Rose milk,Coconut water,Sugarcane juice,Badam milk'], 'Chinese': ['Spring roll,Momo (food),Wonton,Dumpling,Dim sum,Hot and sour soup,Egg drop soup,Baozi,Scallion pancake,Prawn cracker', 'Fried rice,Chow mein,Manchurian (dish),Kung Pao chicken,Mapo tofu,Sweet and sour,Peking duck,Chilli chicken,Lo mein,Sesame chicken', 'Mooncake,Egg tart,Tangyuan,Sesame ball,Mango pudding,Fortune cookie,Almond jelly,Red bean soup,Sponge cake,Tanghulu', "Bubble tea,Jasmine tea,Oolong,Green tea,Soy milk,Chrysanthemum tea,Pu'er tea,Suanmeitang,Lemonade,Iced tea"], 'Italian': ['Bruschetta,Garlic bread,Arancini,Caprese salad,Minestrone,Focaccia,Carpaccio,Crostini,Antipasto,Calamari', 'Pizza Margherita,Lasagne,Spaghetti,Carbonara,Risotto,Ravioli,Gnocchi,Fettuccine Alfredo,Calzone,Penne', 'Tiramisu,Panna cotta,Gelato,Cannoli,Affogato,Zabaione,Biscotti,Panettone,Semifreddo,Sorbet', 'Espresso,Cappuccino,Caffè latte,Caffè macchiato,Italian soda,Lemonade,Hot chocolate,Iced coffee,Chinotto,Orange juice'], 'Fast Food': ['French fries,Onion ring,Chicken nugget,Popcorn chicken,Nachos,Coleslaw,Potato wedges,Mozzarella sticks,Buffalo wing,Garlic bread', 'Hamburger,Cheeseburger,Veggie burger,Hot dog,Fried chicken,Club sandwich,Wrap (food),Taco,Burrito,Quesadilla', 'Brownie (chocolate),Doughnut,Sundae,Waffle,Muffin,Cupcake,Apple pie,Cheesecake,Churro,Cookie', 'Milkshake,Iced coffee,Lemonade,Iced tea,Cola,Smoothie,Hot chocolate,Orange juice,Root beer,Slushie']}
NAMES = {
"North Indian": ["Punjabi Rasoi", "Tunday Junction", "Dilli Darbar"],
"South Indian": ["Dosa Courtyard", "Madras Tiffin Room", "Coconut Grove"],
"Chinese": ["Wok This Way", "Red Lantern", "Momo Station"],
"Italian": ["Trattoria Roma", "Basil & Crust", "Pasta Lane"],
"Fast Food": ["Burger Barn", "Crispy Corner", "The Snack Shack"],
}

AREAS = ["Market Road", "Station Road", "Lake View Street", "Park Avenue", "Temple Lane"]

# Classifications are for the sample menu, not verified restaurant recipes.
NONVEG = {"Kebab","Chicken tikka","Seekh kebab","Butter chicken","Rogan josh","Chicken 65","Egg drop soup","Prawn cracker","Kung Pao chicken","Peking duck","Chilli chicken","Sesame chicken","Carpaccio","Calamari","Carbonara","Chicken nugget","Popcorn chicken","Buffalo wing","Hamburger","Cheeseburger","Hot dog","Fried chicken","Club sandwich","Hyderabadi biryani","Egg tart"}
UNKNOWN = {"Biryani","Momo (food)","Wonton","Dumpling","Dim sum","Hot and sour soup","Baozi","Fried rice","Chow mein","Manchurian (dish)","Mapo tofu","Sweet and sour","Lo mein","Mooncake","Fortune cookie","Sponge cake","Antipasto","Lasagne","Spaghetti","Risotto","Ravioli","Gnocchi","Fettuccine Alfredo","Calzone","Penne","Tiramisu","Panna cotta","Gelato","Cannoli","Zabaione","Biscotti","Panettone","Semifreddo","Wrap (food)","Taco","Burrito","Quesadilla","Brownie (chocolate)","Doughnut","Waffle","Muffin","Cupcake","Apple pie","Cheesecake","Churro","Cookie","Spring roll","Minestrone","Nachos","Parmesan","Arancini","Sundae","Sorbet","Mango pudding","Almond jelly","Red bean soup","Coleslaw","Mozzarella sticks","Caprese salad"}
def dietary(name):
    return False if name in NONVEG else None if name in UNKNOWN else True

def fill():
    for n, r in enumerate(Restaurant.objects.filter(address="").order_by("id")):
        r.address = f"{12 + n * 7}, {AREAS[n % 5]}, Sector {n + 1}"
        r.delivery_time = 20 + n * 7 % 26
        r.save()
        dishes = list(r.dishes.all())
        for d in dishes:
            d.rating = round(3.6 + d.id * 7 % 14 / 10, 1)
        Dish.objects.bulk_update(dishes, ["rating"])

class Command(BaseCommand):
    @transaction.atomic
    def handle(self, *a, **k):
        if Restaurant.objects.exists():
            fill()
            return self.stdout.write("Added missing details")
        development = os.getenv("DEBUG", "1") == "1"
        password = None if os.getenv("TIFFIN_RENDER") == "1" else (os.getenv("DEMO_PASSWORD") or ("TiffinDemo!2026" if development else None))
        if development and not User.objects.filter(username="admin").exists():
            User.objects.create_superuser("admin", password=password)
        n = 0
        for c, (cuisine, names) in enumerate(NAMES.items()):
            for j, name in enumerate(names):
                n += 1
                owner, created = User.objects.get_or_create(username=f"owner{n}")
                if created:
                    owner.set_password(password); owner.save()
                r = Restaurant.objects.create(name=name, cuisine=cuisine, owner=owner)
                Dish.objects.bulk_create(Dish(restaurant=r, name=d, category=cat, is_veg=dietary(d),
                    price=[99, 179, 79, 49][k] + (i * 23 + j * 15 + c * 10) % 120)
                    for k, (cat, row) in enumerate(zip(CATS, MENUS[cuisine]))
                    for i, d in enumerate(row.split(",")))
        fill()
        self.stdout.write("Seeded 15 restaurants, 600 dishes")
