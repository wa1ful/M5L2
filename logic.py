import sqlite3
from config import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import numpy as np

class DB_Map():
    def __init__(self, database):
        self.database = database
        self.user_colors = {}  # {user_id: color}
    
    def create_user_table(self):
        conn = sqlite3.connect(self.database)
        with conn:
            conn.execute('''CREATE TABLE IF NOT EXISTS users_cities (
                                user_id INTEGER,
                                city_id TEXT,
                                FOREIGN KEY(city_id) REFERENCES cities(id)
                            )''')
            conn.commit()
            
            conn.execute('''CREATE TABLE IF NOT EXISTS user_settings (
                                user_id INTEGER PRIMARY KEY,
                                marker_color TEXT DEFAULT 'blue',
                                map_style TEXT DEFAULT 'natural'
                            )''')
            conn.commit()
    
    def add_city(self, user_id, city_name):
        conn = sqlite3.connect(self.database)
        with conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM cities WHERE city=?", (city_name,))
            city_data = cursor.fetchone()
            if city_data:
                city_id = city_data[0]  
                conn.execute('INSERT INTO users_cities VALUES (?, ?)', (user_id, city_id))
                conn.commit()
                return 1
            else:
                return 0
    
    def select_cities(self, user_id):
        conn = sqlite3.connect(self.database)
        with conn:
            cursor = conn.cursor()
            cursor.execute('''SELECT cities.city 
                            FROM users_cities  
                            JOIN cities ON users_cities.city_id = cities.id
                            WHERE users_cities.user_id = ?''', (user_id,))
            cities = [row[0] for row in cursor.fetchall()]
            return cities
    
    def get_coordinates(self, city_name):
        conn = sqlite3.connect(self.database)
        with conn:
            cursor = conn.cursor()
            cursor.execute('''SELECT lat, lng
                            FROM cities  
                            WHERE city = ?''', (city_name,))
            coordinates = cursor.fetchone()
            return coordinates
    
    def set_marker_color(self, user_id, color):
        conn = sqlite3.connect(self.database)
        with conn:
            conn.execute('INSERT OR REPLACE INTO user_settings (user_id, marker_color) VALUES (?, ?)', 
                        (user_id, color))
            conn.commit()
            self.user_colors[user_id] = color
    
    def get_marker_color(self, user_id):
        conn = sqlite3.connect(self.database)
        with conn:
            cursor = conn.cursor()
            cursor.execute('SELECT marker_color FROM user_settings WHERE user_id = ?', (user_id,))
            result = cursor.fetchone()
            if result:
                return result[0]
            return 'blue'
    
    def create_grapf(self, path, cities, user_id=None, color=None):
        if color is None and user_id:
            color = self.get_marker_color(user_id)
        elif color is None:
            color = 'blue'
        
        fig = plt.figure(figsize=(12, 8))
        ax = plt.axes(projection=ccrs.PlateCarree())
        
        ax.add_feature(cfeature.LAND, color='lightgray', edgecolor='black', linewidth=0.5)
        ax.add_feature(cfeature.OCEAN, color='lightblue', alpha=0.7)
        ax.add_feature(cfeature.LAKES, color='lightblue', alpha=0.5)
        ax.add_feature(cfeature.RIVERS, color='blue', linewidth=0.5)
        ax.add_feature(cfeature.BORDERS, linestyle=':', linewidth=0.5)
        ax.add_feature(cfeature.COASTLINE, linewidth=0.5)
        
        ax.gridlines(draw_labels=True, dms=True, x_inline=False, y_inline=False, 
                    linewidth=0.3, color='gray', alpha=0.5)
        
        if isinstance(cities, list):
            for city in cities:
                coordinates = self.get_coordinates(city)
                if coordinates:
                    lat, lng = coordinates
                    ax.plot(lng, lat, color=color, linewidth=2, marker='o', 
                           markersize=8, transform=ccrs.Geodetic())
                    ax.text(lng + 1, lat + 1, city, fontsize=10, 
                           transform=ccrs.Geodetic(), 
                           bbox=dict(boxstyle="round,pad=0.3", facecolor="white", alpha=0.7))
        else:
            coordinates = self.get_coordinates(cities)
            if coordinates:
                lat, lng = coordinates
                ax.plot(lng, lat, color=color, linewidth=2, marker='o', 
                       markersize=10, transform=ccrs.Geodetic())
                ax.text(lng + 1, lat + 1, cities, fontsize=12, 
                       transform=ccrs.Geodetic(),
                       bbox=dict(boxstyle="round,pad=0.3", facecolor="white", alpha=0.7))
        
        ax.set_global()
        plt.savefig(path, dpi=150, bbox_inches='tight')
        plt.close()
    
    def create_advanced_map(self, path, cities, user_id=None):
        color = self.get_marker_color(user_id) if user_id else 'blue'
        
        fig = plt.figure(figsize=(14, 10))
        
        projections = {
            'platecarree': ccrs.PlateCarree(),
            'mollweide': ccrs.Mollweide(),
            'orthographic': ccrs.Orthographic(central_longitude=0, central_latitude=0),
            'robinson': ccrs.Robinson()
        }
        
        ax = plt.axes(projection=projections['platecarree'])
        
        ax.add_feature(cfeature.LAND, color='#e8d9b0', edgecolor='#8b5a2b', linewidth=0.5)
        ax.add_feature(cfeature.OCEAN, color='#87CEEB', alpha=0.9)
        ax.add_feature(cfeature.LAKES, color='#87CEEB', alpha=0.7)
        ax.add_feature(cfeature.RIVERS, color='#4682B4', linewidth=0.8)
        ax.add_feature(cfeature.BORDERS, linestyle='-', linewidth=0.3, alpha=0.5)
        ax.add_feature(cfeature.COASTLINE, linewidth=0.8, edgecolor='black')
        
        mountain_peaks = [
            ('Everest', 86.92, 27.99),
            ('K2', 76.51, 35.88),
            ('Kilimanjaro', 37.35, -3.07),
            ('Elbrus', 42.44, 43.35),
            ('Aconcagua', -70.01, -32.65),
            ('Denali', -151.01, 63.07)
        ]
        
        for name, lng, lat in mountain_peaks:
            ax.plot(lng, lat, color='brown', marker='^', markersize=6, 
                   transform=ccrs.Geodetic())
            ax.text(lng + 2, lat + 1, name, fontsize=8, transform=ccrs.Geodetic(),
                   bbox=dict(boxstyle="round,pad=0.2", facecolor="white", alpha=0.6))
        
        major_rivers = [
            ('Amazon', -60.0, -3.0),
            ('Nile', 31.0, 23.0),
            ('Yangtze', 110.0, 30.0),
            ('Mississippi', -90.0, 35.0),
            ('Yenisei', 90.0, 55.0)
        ]
        
        for name, lng, lat in major_rivers:
            ax.text(lng, lat, f'★ {name}', fontsize=8, transform=ccrs.Geodetic(),
                   color='darkblue', style='italic',
                   bbox=dict(boxstyle="round,pad=0.2", facecolor="lightblue", alpha=0.5))
        
        for city in cities:
            coordinates = self.get_coordinates(city)
            if coordinates:
                lat, lng = coordinates
                ax.plot(lng, lat, color=color, linewidth=2, marker='o', 
                       markersize=9, transform=ccrs.Geodetic())
                ax.text(lng + 1.5, lat + 1, city, fontsize=10, 
                       transform=ccrs.Geodetic(),
                       bbox=dict(boxstyle="round,pad=0.4", facecolor=color, alpha=0.8, color='white'))
        
        ax.set_global()
        plt.title(f'Interactive Map - {len(cities)} Cities', fontsize=16, pad=20)
        plt.savefig(path, dpi=150, bbox_inches='tight')
        plt.close()
    
    def draw_distance(self, city1, city2):
        pass

if __name__=="__main__":
    m = DB_Map(DATABASE)
    m.create_user_table()
