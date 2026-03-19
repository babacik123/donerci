#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DÖNERCI YÖNETİM SİSTEMİ - BACKEND
Flask + SQLite Veritabanı
Geliştirilmiş Sürüm: Masa Not Eklemesi ve Sipariş Yönetimi
"""
from flask import Flask, render_template_string, request, jsonify
from flask_cors import CORS
import sqlite3
from datetime import date, datetime
import os
import json

app = Flask(__name__)
CORS(app)

DB_FILE = "donerci.db"

def get_db():
    """Veritabanı bağlantısı al"""
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Veritabanını başlat"""
    if os.path.exists(DB_FILE):
        return
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.executescript("""
        CREATE TABLE urunler (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ad TEXT NOT NULL,
            kategori TEXT NOT NULL,
            fiyat DECIMAL(10,2) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE TABLE masalar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            masa_no INTEGER UNIQUE NOT NULL,
            durum TEXT DEFAULT 'empty',
            toplam_tutar DECIMAL(10,2) DEFAULT 0,
            masa_notu TEXT DEFAULT ''
        );
        
        CREATE TABLE siparisler (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            siparis_no TEXT UNIQUE,
            masa_id INTEGER NOT NULL,
            durum TEXT DEFAULT 'open',
            toplam_tutar DECIMAL(10,2) DEFAULT 0,
            odeme_yontemi TEXT,
            odenme_tutari DECIMAL(10,2),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            completed_at TIMESTAMP,
            FOREIGN KEY (masa_id) REFERENCES masalar(id)
        );
        
        CREATE TABLE siparis_urunler (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            siparis_id INTEGER NOT NULL,
            urun_id INTEGER NOT NULL,
            ad TEXT NOT NULL,
            miktar INTEGER DEFAULT 1,
            birim_fiyat DECIMAL(10,2),
            FOREIGN KEY (siparis_id) REFERENCES siparisler(id),
            FOREIGN KEY (urun_id) REFERENCES urunler(id)
        );
        
        CREATE TABLE rapor (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tarih DATE DEFAULT CURRENT_DATE,
            nakit_gelir DECIMAL(10,2) DEFAULT 0,
            kart_gelir DECIMAL(10,2) DEFAULT 0,
            toplam_gelir DECIMAL(10,2) DEFAULT 0,
            UNIQUE(tarih)
        );

        CREATE TABLE giderler (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tarih DATE DEFAULT CURRENT_DATE,
            aciklama TEXT NOT NULL,
            tutar DECIMAL(10,2) NOT NULL,
            kategori TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    
    # Demo ürünleri ekle
    demo_urunler = [
        ("Tavuk Dürüm", "Tavuk", 85.00),
        ("Tavuk Yarım", "Tavuk", 65.00),
        ("Tavuk Porsiyon 60g", "Tavuk", 55.00),
        ("Tavuk Porsiyon 80g", "Tavuk", 65.00),
        ("Tavuk Porsiyon 100g", "Tavuk", 75.00),
        ("Et Dürüm", "Et", 105.00),
        ("Et Yarım", "Et", 85.00),
        ("Et Porsiyon 60g", "Et", 75.00),
        ("Et Porsiyon 80g", "Et", 85.00),
        ("Et Porsiyon 100g", "Et", 95.00),
        ("Gazoz (Can)", "İçecek", 12.00),
        ("Ayran", "İçecek", 10.00),
        ("Çay", "İçecek", 8.00),
        ("Kahve", "İçecek", 15.00),
        ("Salata", "Yan", 25.00),
        ("Patates", "Yan", 20.00),
        ("Ekmek", "Yan", 5.00),
    ]
    
    for ad, kat, fiyat in demo_urunler:
        cursor.execute(
            "INSERT INTO urunler (ad, kategori, fiyat) VALUES (?, ?, ?)",
            (ad, kat, fiyat)
        )
    
    # 20 masa oluştur
    for i in range(1, 21):
        cursor.execute(
            "INSERT INTO masalar (masa_no) VALUES (?)",
            (i,)
        )
    
    conn.commit()
    conn.close()

# API ENDPOINTS

@app.route('/api/urunler', methods=['GET'])
def get_urunler():
    """Tüm ürünleri getir"""
    conn = get_db()
    urunler = conn.execute('SELECT * FROM urunler ORDER BY kategori, ad').fetchall()
    conn.close()
    return jsonify([dict(u) for u in urunler])

@app.route('/api/urunler', methods=['POST'])
def add_urun():
    """Yeni ürün ekle"""
    data = request.json
    if not data.get('ad') or not data.get('fiyat'):
        return jsonify({'error': 'Ürün adı ve fiyat gerekli'}), 400
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO urunler (ad, kategori, fiyat) VALUES (?, ?, ?)",
        (data['ad'], data.get('kategori', 'Diğer'), data['fiyat'])
    )
    conn.commit()
    urun_id = cursor.lastrowid
    conn.close()
    
    return jsonify({'id': urun_id, 'message': 'Ürün eklendi'}), 201

@app.route('/api/urunler/<int:urun_id>', methods=['PUT'])
def update_urun(urun_id):
    """Ürünü güncelle"""
    data = request.json
    conn = get_db()
    cursor = conn.cursor()
    
    if 'fiyat' in data:
        cursor.execute("UPDATE urunler SET fiyat = ? WHERE id = ?", (data['fiyat'], urun_id))
    if 'ad' in data:
        cursor.execute("UPDATE urunler SET ad = ? WHERE id = ?", (data['ad'], urun_id))
    if 'kategori' in data:
        cursor.execute("UPDATE urunler SET kategori = ? WHERE id = ?", (data['kategori'], urun_id))
    
    conn.commit()
    conn.close()
    
    return jsonify({'message': 'Ürün güncellendi'}), 200

@app.route('/api/urunler/<int:urun_id>', methods=['DELETE'])
def delete_urun(urun_id):
    """Ürünü sil"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM urunler WHERE id = ?", (urun_id,))
    conn.commit()
    conn.close()
    
    return jsonify({'message': 'Ürün silindi'}), 200

@app.route('/api/masalar', methods=['GET'])
def get_masalar():
    """Masaları getir"""
    conn = get_db()
    masalar = conn.execute('''
        SELECT m.*, COALESCE(SUM(s.toplam_tutar), 0) as toplam 
        FROM masalar m 
        LEFT JOIN siparisler s ON m.id = s.masa_id AND s.durum = 'open' 
        GROUP BY m.id 
        ORDER BY m.masa_no
    ''').fetchall()
    conn.close()
    return jsonify([dict(m) for m in masalar])

@app.route('/api/masalar/<int:masa_id>', methods=['GET'])
def get_masa(masa_id):
    """Masa detaylarını getir"""
    conn = get_db()
    masa = conn.execute('SELECT * FROM masalar WHERE id = ?', (masa_id,)).fetchone()
    conn.close()
    
    if masa:
        return jsonify(dict(masa))
    return jsonify({'error': 'Masa bulunamadı'}), 404

@app.route('/api/masalar/<int:masa_id>/notu', methods=['POST'])
def update_masa_notu(masa_id):
    """Masa notunu güncelle"""
    data = request.json
    notu = data.get('notu', '')
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE masalar SET masa_notu = ? WHERE id = ?", (notu, masa_id))
    conn.commit()
    conn.close()
    
    return jsonify({'message': 'Not kaydedildi'}), 200

@app.route('/api/siparisler', methods=['POST'])
def create_siparis():
    """Yeni sipariş aç"""
    data = request.json
    masa_id = data.get('masa_id')
    
    conn = get_db()
    cursor = conn.cursor()
    
    # Açık sipariş varsa hata ver
    existing = cursor.execute(
        "SELECT id FROM siparisler WHERE masa_id = ? AND durum = 'open'",
        (masa_id,)
    ).fetchone()
    
    if existing:
        siparis_id = existing['id']
    else:
        # Benzersiz siparis_no üret (Ebu-00001, Ebu-00002 vs)
        last_siparis = cursor.execute(
            "SELECT MAX(id) as max_id FROM siparisler"
        ).fetchone()
        
        next_number = (last_siparis['max_id'] or 0) + 1
        siparis_no = f"Ebu-{next_number:05d}"
        
        cursor.execute(
            "INSERT INTO siparisler (masa_id, siparis_no) VALUES (?, ?)",
            (masa_id, siparis_no)
        )
        siparis_id = cursor.lastrowid
        cursor.execute(
            "UPDATE masalar SET durum = 'occupied' WHERE id = ?",
            (masa_id,)
        )
    
    conn.commit()
    conn.close()
    
    return jsonify({'siparis_id': siparis_id}), 201

@app.route('/api/siparisler/<int:siparis_id>', methods=['GET'])
def get_siparis(siparis_id):
    """Sipariş detaylarını getir"""
    conn = get_db()
    siparis = conn.execute(
        "SELECT * FROM siparisler WHERE id = ?",
        (siparis_id,)
    ).fetchone()
    
    urunler = conn.execute('''
        SELECT su.*, u.ad, u.fiyat 
        FROM siparis_urunler su 
        JOIN urunler u ON su.urun_id = u.id 
        WHERE su.siparis_id = ?
    ''', (siparis_id,)).fetchall()
    
    conn.close()
    
    return jsonify({
        'siparis': dict(siparis) if siparis else None,
        'urunler': [dict(u) for u in urunler]
    })

@app.route('/api/siparisler/<int:siparis_id>/urun', methods=['POST'])
def add_to_siparis(siparis_id):
    """Siparişe ürün ekle"""
    data = request.json
    urun_id = data.get('urun_id')
    
    conn = get_db()
    cursor = conn.cursor()
    
    # Sipariş bilgisini al
    siparis = cursor.execute(
        "SELECT * FROM siparisler WHERE id = ?",
        (siparis_id,)
    ).fetchone()
    
    if not siparis:
        return jsonify({'error': 'Sipariş bulunamadı'}), 404
    
    # Ürün bilgilerini al
    urun = cursor.execute(
        "SELECT ad, fiyat FROM urunler WHERE id = ?",
        (urun_id,)
    ).fetchone()
    
    if not urun:
        return jsonify({'error': 'Ürün bulunamadı'}), 404
    
    # Aynı ürün varsa miktarı arttır
    existing = cursor.execute(
        "SELECT id, miktar FROM siparis_urunler WHERE siparis_id = ? AND urun_id = ?",
        (siparis_id, urun_id)
    ).fetchone()
    
    if existing:
        cursor.execute(
            "UPDATE siparis_urunler SET miktar = miktar + 1 WHERE id = ?",
            (existing['id'],)
        )
    else:
        cursor.execute(
            "INSERT INTO siparis_urunler (siparis_id, urun_id, ad, miktar, birim_fiyat) VALUES (?, ?, ?, 1, ?)",
            (siparis_id, urun_id, urun['ad'], urun['fiyat'])
        )
    
    # Toplam tutarı güncelle
    toplam = cursor.execute(
        "SELECT SUM(su.miktar * su.birim_fiyat) as total FROM siparis_urunler su WHERE siparis_id = ?",
        (siparis_id,)
    ).fetchone()
    
    yeni_toplam = toplam['total'] or 0
    
    cursor.execute(
        "UPDATE siparisler SET toplam_tutar = ? WHERE id = ?",
        (yeni_toplam, siparis_id)
    )
    
    # Masanın toplam tutarını güncelle
    cursor.execute("""
        UPDATE masalar SET toplam_tutar = 
        (SELECT COALESCE(SUM(toplam_tutar), 0) FROM siparisler WHERE masa_id = (SELECT masa_id FROM siparisler WHERE id = ?) AND durum = 'open')
        WHERE id = (SELECT masa_id FROM siparisler WHERE id = ?)
    """, (siparis_id, siparis_id))
    
    # Eğer sipariş tamamlanmışsa raporu güncelle
    if siparis['durum'] == 'completed' and siparis['odeme_yontemi']:
        from datetime import datetime as dt
        
        # Eski tutarla raporu düşürüp yeni tutarla arttır
        eski_tutar = siparis['toplam_tutar'] or 0
        fark = yeni_toplam - eski_tutar
        
        # completed_at'i parse et (format: '2026-03-19 02:50:05')
        try:
            completed_dt = dt.strptime(siparis['completed_at'], '%Y-%m-%d %H:%M:%S')
            tarih = completed_dt.date()
        except:
            # Format değişkense fallback
            tarih_str = siparis['completed_at'].split(' ')[0]
            tarih = dt.strptime(tarih_str, '%Y-%m-%d').date()
        
        rapor = cursor.execute(
            "SELECT id FROM rapor WHERE tarih = ?",
            (str(tarih),)
        ).fetchone()
        
        if siparis['odeme_yontemi'] == 'nakit':
            if rapor:
                # Rapor varsa UPDATE
                cursor.execute(
                    "UPDATE rapor SET nakit_gelir = nakit_gelir + ?, toplam_gelir = toplam_gelir + ? WHERE tarih = ?",
                    (fark, fark, str(tarih))
                )
            else:
                # Rapor yoksa INSERT (yeni tutarla, eski tutar dikkate alınarak)
                cursor.execute(
                    "INSERT INTO rapor (tarih, nakit_gelir, toplam_gelir) VALUES (?, ?, ?)",
                    (str(tarih), yeni_toplam, yeni_toplam)
                )
        elif siparis['odeme_yontemi'] == 'kart':
            if rapor:
                # Rapor varsa UPDATE
                cursor.execute(
                    "UPDATE rapor SET kart_gelir = kart_gelir + ?, toplam_gelir = toplam_gelir + ? WHERE tarih = ?",
                    (fark, fark, str(tarih))
                )
            else:
                # Rapor yoksa INSERT (yeni tutarla)
                cursor.execute(
                    "INSERT INTO rapor (tarih, kart_gelir, toplam_gelir) VALUES (?, ?, ?)",
                    (str(tarih), yeni_toplam, yeni_toplam)
                )
    
    conn.commit()
    conn.close()
    
    return jsonify({'message': 'Ürün eklendi'}), 201

@app.route('/api/siparisler/<int:siparis_id>/urun/<int:urun_id>/azalt', methods=['PUT'])
def decrease_quantity(siparis_id, urun_id):
    """Ürünün miktarını azalt, 0 olunca sil"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Sipariş bilgisini al
    siparis = cursor.execute(
        "SELECT * FROM siparisler WHERE id = ?",
        (siparis_id,)
    ).fetchone()
    
    if not siparis:
        return jsonify({'error': 'Sipariş bulunamadı'}), 404
    
    # Ürünün miktarını kontrol et
    item = cursor.execute(
        "SELECT miktar, birim_fiyat FROM siparis_urunler WHERE siparis_id = ? AND urun_id = ?",
        (siparis_id, urun_id)
    ).fetchone()
    
    if not item:
        return jsonify({'error': 'Ürün bulunamadı'}), 404
    
    # Çıkarılacak ürün tutarını hesapla (silinecek adet kadar)
    cikarilan_tutar = item['birim_fiyat']  # 1 adet çıkarıldığı için birim fiyat
    
    # Miktar 1 ise sil, değilse 1 azalt
    if item['miktar'] <= 1:
        cursor.execute(
            "DELETE FROM siparis_urunler WHERE siparis_id = ? AND urun_id = ?",
            (siparis_id, urun_id)
        )
    else:
        cursor.execute(
            "UPDATE siparis_urunler SET miktar = miktar - 1 WHERE siparis_id = ? AND urun_id = ?",
            (siparis_id, urun_id)
        )
    
    # Toplam tutarı güncelle
    toplam = cursor.execute(
        "SELECT SUM(su.miktar * su.birim_fiyat) as total FROM siparis_urunler su WHERE siparis_id = ?",
        (siparis_id,)
    ).fetchone()
    
    yeni_toplam = toplam['total'] or 0
    
    cursor.execute(
        "UPDATE siparisler SET toplam_tutar = ? WHERE id = ?",
        (yeni_toplam, siparis_id)
    )
    
    # Eğer sipariş tamamlanmışsa raporu da güncelle
    if siparis['durum'] == 'completed' and siparis['odeme_yontemi']:
        from datetime import datetime as dt
        
        try:
            completed_dt = dt.strptime(siparis['completed_at'], '%Y-%m-%d %H:%M:%S')
            tarih = completed_dt.date()
        except:
            tarih_str = siparis['completed_at'].split(' ')[0]
            tarih = dt.strptime(tarih_str, '%Y-%m-%d').date()
        
        rapor = cursor.execute(
            "SELECT id FROM rapor WHERE tarih = ?",
            (str(tarih),)
        ).fetchone()
        
        if rapor:
            if siparis['odeme_yontemi'] == 'nakit':
                cursor.execute(
                    "UPDATE rapor SET nakit_gelir = nakit_gelir - ?, toplam_gelir = toplam_gelir - ? WHERE tarih = ?",
                    (cikarilan_tutar, cikarilan_tutar, str(tarih))
                )
            elif siparis['odeme_yontemi'] == 'kart':
                cursor.execute(
                    "UPDATE rapor SET kart_gelir = kart_gelir - ?, toplam_gelir = toplam_gelir - ? WHERE tarih = ?",
                    (cikarilan_tutar, cikarilan_tutar, str(tarih))
                )
    
    conn.commit()
    conn.close()
    
    return jsonify({'message': 'Miktar azaltıldı'}), 200

@app.route('/api/siparisler/<int:siparis_id>/urun/<int:urun_id>', methods=['DELETE'])
def remove_from_siparis(siparis_id, urun_id):
    """Siparişten ürün tamamen çıkar"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Sipariş bilgisini al
    siparis = cursor.execute(
        "SELECT * FROM siparisler WHERE id = ?",
        (siparis_id,)
    ).fetchone()
    
    if not siparis:
        return jsonify({'error': 'Sipariş bulunamadı'}), 404
    
    # Çıkarılacak ürünün tutarını al
    urun_item = cursor.execute(
        "SELECT miktar, birim_fiyat FROM siparis_urunler WHERE siparis_id = ? AND urun_id = ?",
        (siparis_id, urun_id)
    ).fetchone()
    
    if not urun_item:
        return jsonify({'error': 'Ürün bulunamadı'}), 404
    
    urun_tutari = urun_item['miktar'] * urun_item['birim_fiyat']
    
    cursor.execute(
        "DELETE FROM siparis_urunler WHERE siparis_id = ? AND urun_id = ?",
        (siparis_id, urun_id)
    )
    
    # Toplam tutarı güncelle
    toplam = cursor.execute(
        "SELECT SUM(su.miktar * su.birim_fiyat) as total FROM siparis_urunler su WHERE siparis_id = ?",
        (siparis_id,)
    ).fetchone()
    
    yeni_toplam = toplam['total'] or 0
    
    cursor.execute(
        "UPDATE siparisler SET toplam_tutar = ? WHERE id = ?",
        (yeni_toplam, siparis_id)
    )
    
    # Eğer sipariş tamamlanmışsa raporu da güncelle
    if siparis['durum'] == 'completed' and siparis['odeme_yontemi']:
        from datetime import datetime as dt
        
        # completed_at'i parse et (format: '2026-03-19 02:50:05')
        try:
            completed_dt = dt.strptime(siparis['completed_at'], '%Y-%m-%d %H:%M:%S')
            tarih = completed_dt.date()
        except:
            # Format değişkense fallback
            tarih_str = siparis['completed_at'].split(' ')[0]
            tarih = dt.strptime(tarih_str, '%Y-%m-%d').date()
        
        rapor = cursor.execute(
            "SELECT id FROM rapor WHERE tarih = ?",
            (str(tarih),)
        ).fetchone()
        
        if siparis['odeme_yontemi'] == 'nakit':
            if rapor:
                cursor.execute(
                    "UPDATE rapor SET nakit_gelir = nakit_gelir - ?, toplam_gelir = toplam_gelir - ? WHERE tarih = ?",
                    (urun_tutari, urun_tutari, str(tarih))
                )
        elif siparis['odeme_yontemi'] == 'kart':
            if rapor:
                cursor.execute(
                    "UPDATE rapor SET kart_gelir = kart_gelir - ?, toplam_gelir = toplam_gelir - ? WHERE tarih = ?",
                    (urun_tutari, urun_tutari, str(tarih))
                )
    
    conn.commit()
    conn.close()
    
    return jsonify({'message': 'Ürün çıkarıldı'}), 200

@app.route('/api/siparisler/<int:siparis_id>/odeme', methods=['POST'])
def payment(siparis_id):
    """Ödeme yap"""
    try:
        data = request.json
        
        conn = get_db()
        cursor = conn.cursor()
        
        siparis = cursor.execute(
            "SELECT * FROM siparisler WHERE id = ?",
            (siparis_id,)
        ).fetchone()
        
        if not siparis:
            return jsonify({'error': 'Sipariş bulunamadı'}), 404
        
        odeme_yontemi = data.get('odeme_yontemi', 'nakit')
        odenen_tutar = data.get('odenen_tutar')
        bos_masa = data.get('bos_masa', False)
        
        # 0₺ ise sipariş_no'yu boş bırak
        if bos_masa or siparis['toplam_tutar'] == 0:
            cursor.execute(
                "UPDATE siparisler SET siparis_no = NULL, durum = 'completed', odeme_yontemi = ?, odenme_tutari = ?, completed_at = CURRENT_TIMESTAMP WHERE id = ?",
                (odeme_yontemi, odenen_tutar, siparis_id)
            )
        else:
            cursor.execute(
                "UPDATE siparisler SET durum = 'completed', odeme_yontemi = ?, odenme_tutari = ?, completed_at = CURRENT_TIMESTAMP WHERE id = ?",
                (odeme_yontemi, odenen_tutar, siparis_id)
            )
        
        # Masayı boşalt
        cursor.execute(
            "UPDATE masalar SET durum = 'empty', toplam_tutar = 0, masa_notu = '' WHERE id = ?",
            (siparis['masa_id'],)
        )
        
        # Raporu güncelle (0₺ değilse)
        today = date.today()
        
        # Eğer 0₺ degilse raporu güncelle
        if siparis['toplam_tutar'] > 0:
            rapor = cursor.execute(
                "SELECT id FROM rapor WHERE tarih = ?",
                (today,)
            ).fetchone()
            
            if odeme_yontemi == 'nakit':
                if rapor:
                    cursor.execute(
                        "UPDATE rapor SET nakit_gelir = nakit_gelir + ?, toplam_gelir = toplam_gelir + ? WHERE tarih = ?",
                        (siparis['toplam_tutar'], siparis['toplam_tutar'], today)
                    )
                else:
                    cursor.execute(
                        "INSERT INTO rapor (tarih, nakit_gelir, toplam_gelir) VALUES (?, ?, ?)",
                        (today, siparis['toplam_tutar'], siparis['toplam_tutar'])
                    )
            elif odeme_yontemi == 'kart':
                if rapor:
                    cursor.execute(
                        "UPDATE rapor SET kart_gelir = kart_gelir + ?, toplam_gelir = toplam_gelir + ? WHERE tarih = ?",
                        (siparis['toplam_tutar'], siparis['toplam_tutar'], today)
                    )
                else:
                    cursor.execute(
                        "INSERT INTO rapor (tarih, kart_gelir, toplam_gelir) VALUES (?, ?, ?)",
                        (today, siparis['toplam_tutar'], siparis['toplam_tutar'])
                    )
        
        conn.commit()
        conn.close()
        
        para_ustu = odenen_tutar - siparis['toplam_tutar'] if odenen_tutar else 0
        
        return jsonify({
            'message': 'Ödeme alındı',
            'para_ustu': para_ustu
        }), 200
    
    except Exception as e:
        print(f"Ödeme hatası: {str(e)}")
        return jsonify({'error': f'Hata: {str(e)}'}), 500

@app.route('/api/giderler', methods=['POST'])
def add_gider():
    """Gider ekle"""
    data = request.json
    aciklama = data.get('aciklama')
    tutar = data.get('tutar')
    kategori = data.get('kategori', 'Diğer')
    tarih = data.get('tarih', str(date.today()))
    
    if not aciklama or not tutar:
        return jsonify({'error': 'Açıklama ve tutar gerekli'}), 400
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO giderler (tarih, aciklama, tutar, kategori) VALUES (?, ?, ?, ?)",
        (tarih, aciklama, tutar, kategori)
    )
    conn.commit()
    gider_id = cursor.lastrowid
    conn.close()
    
    return jsonify({'id': gider_id, 'message': 'Gider eklendi'}), 201

@app.route('/api/giderler', methods=['GET'])
def get_giderler():
    """Belirli bir tarihin giderlerini getir"""
    tarih = request.args.get('tarih', str(date.today()))
    
    conn = get_db()
    giderler = conn.execute(
        'SELECT * FROM giderler WHERE tarih = ? ORDER BY created_at DESC',
        (tarih,)
    ).fetchall()
    conn.close()
    
    return jsonify([dict(g) for g in giderler])

@app.route('/api/giderler/<int:gider_id>', methods=['DELETE'])
def delete_gider(gider_id):
    """Gider sil"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM giderler WHERE id = ?", (gider_id,))
    conn.commit()
    conn.close()
    
    return jsonify({'message': 'Gider silindi'}), 200

@app.route('/api/siparisler/<int:siparis_id>/full', methods=['GET'])
def get_siparis_full(siparis_id):
    """Sipariş tam detaylarını getir"""
    conn = get_db()
    siparis = conn.execute(
        "SELECT s.*, m.masa_no FROM siparisler s JOIN masalar m ON s.masa_id = m.id WHERE s.id = ?",
        (siparis_id,)
    ).fetchone()
    
    urunler = conn.execute('''
        SELECT su.urun_id, u.ad, su.miktar, su.birim_fiyat 
        FROM siparis_urunler su
        JOIN urunler u ON su.urun_id = u.id
        WHERE su.siparis_id = ?
    ''', (siparis_id,)).fetchall()
    
    conn.close()
    
    if siparis:
        s_dict = dict(siparis)
        s_dict['urunler'] = [dict(u) for u in urunler]
        return jsonify(s_dict)
    
    return jsonify({'error': 'Sipariş bulunamadı'}), 404

@app.route('/api/siparisler/<int:siparis_id>', methods=['DELETE'])
def delete_siparis(siparis_id):
    """Siparişi tamamen sil ve raporu güncelle"""
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        # Sipariş bilgisini al
        siparis = cursor.execute(
            "SELECT * FROM siparisler WHERE id = ?",
            (siparis_id,)
        ).fetchone()
        
        if not siparis:
            return jsonify({'error': 'Sipariş bulunamadı'}), 404
        
        # Eğer tamamlanmış sipariş ise raporu güncelle
        if siparis['durum'] == 'completed' and siparis['toplam_tutar'] and siparis['toplam_tutar'] > 0 and siparis['odeme_yontemi']:
            from datetime import datetime as dt
            
            try:
                completed_dt = dt.strptime(siparis['completed_at'], '%Y-%m-%d %H:%M:%S')
                tarih = completed_dt.date()
            except:
                tarih_str = siparis['completed_at'].split(' ')[0]
                tarih = dt.strptime(tarih_str, '%Y-%m-%d').date()
            
            rapor = cursor.execute(
                "SELECT id FROM rapor WHERE tarih = ?",
                (str(tarih),)
            ).fetchone()
            
            if rapor:
                if siparis['odeme_yontemi'] == 'nakit':
                    cursor.execute(
                        "UPDATE rapor SET nakit_gelir = nakit_gelir - ?, toplam_gelir = toplam_gelir - ? WHERE tarih = ?",
                        (siparis['toplam_tutar'], siparis['toplam_tutar'], str(tarih))
                    )
                elif siparis['odeme_yontemi'] == 'kart':
                    cursor.execute(
                        "UPDATE rapor SET kart_gelir = kart_gelir - ?, toplam_gelir = toplam_gelir - ? WHERE tarih = ?",
                        (siparis['toplam_tutar'], siparis['toplam_tutar'], str(tarih))
                    )
        
        # Siparişe ait ürünleri sil
        cursor.execute(
            "DELETE FROM siparis_urunler WHERE siparis_id = ?",
            (siparis_id,)
        )
        
        # Siparişi sil
        cursor.execute(
            "DELETE FROM siparisler WHERE id = ?",
            (siparis_id,)
        )
        
        # Masayı boşalt
        cursor.execute(
            "UPDATE masalar SET durum = 'empty', toplam_tutar = 0, masa_notu = '' WHERE id = ?",
            (siparis['masa_id'],)
        )
        
        conn.commit()
        conn.close()
        
        return jsonify({'message': 'Sipariş silindi'}), 200
    
    except Exception as e:
        print(f"Silme hatası: {str(e)}")
        return jsonify({'error': f'Hata: {str(e)}'}), 500

@app.route('/api/rapor', methods=['GET'])
def get_rapor():
    """Günlük rapor getir"""
    tarih = request.args.get('tarih', str(date.today()))
    
    conn = get_db()
    rapor = conn.execute(
        "SELECT * FROM rapor WHERE tarih = ?",
        (tarih,)
    ).fetchone()
    conn.close()
    
    if rapor:
        return jsonify(dict(rapor))
    
    return jsonify({
        'tarih': tarih,
        'nakit_gelir': 0,
        'kart_gelir': 0,
        'toplam_gelir': 0
    })

@app.route('/api/rapor/detay', methods=['GET'])
def get_rapor_detay():
    """Günlük/Haftalık/Aylık raporun detaylı versiyonu"""
    tarih = request.args.get('tarih', str(date.today()))
    tip = request.args.get('tip', 'gunluk')  # gunluk, haftalik, aylik
    
    conn = get_db()
    
    if tip == 'gunluk':
        # Belirli bir gün
        siparisler = conn.execute('''
            SELECT s.id, s.siparis_no, s.masa_id, s.toplam_tutar, s.odeme_yontemi, 
                   s.created_at, s.completed_at,
                   m.masa_no
            FROM siparisler s
            JOIN masalar m ON s.masa_id = m.id
            WHERE DATE(s.completed_at) = ? AND s.durum = 'completed' AND s.siparis_no IS NOT NULL
            ORDER BY s.completed_at DESC
        ''', (tarih,)).fetchall()
        
        # Rapor tutarlarını veritabanından doğrudan hesapla
        rapor_calc = conn.execute('''
            SELECT 
                COALESCE(SUM(CASE WHEN odeme_yontemi = 'nakit' AND toplam_tutar > 0 THEN toplam_tutar ELSE 0 END), 0) as nakit_gelir,
                COALESCE(SUM(CASE WHEN odeme_yontemi = 'kart' AND toplam_tutar > 0 THEN toplam_tutar ELSE 0 END), 0) as kart_gelir,
                COALESCE(SUM(CASE WHEN toplam_tutar > 0 THEN toplam_tutar ELSE 0 END), 0) as toplam_gelir
            FROM siparisler
            WHERE DATE(completed_at) = ? AND durum = 'completed' AND siparis_no IS NOT NULL
        ''', (tarih,)).fetchone()
        
        # Eğer rapor tablosu varsa onu kullan (gider hesaplanırken rapor tablosundan gelir alındığından), yoksa hesaplananı kullan
        rapor_table = conn.execute(
            "SELECT * FROM rapor WHERE tarih = ?",
            (tarih,)
        ).fetchone()
        
        if rapor_table:
            rapor = rapor_table
        else:
            # Rapor tablosu yoksa hesaplananı dict'e çevir
            rapor = rapor_calc
        
        tarih_baslik = f"Günlük Rapor - {tarih}"
        
    elif tip == 'haftalik':
        # Tarihten önceki 7 gün
        from datetime import timedelta
        target_date = datetime.strptime(tarih, '%Y-%m-%d').date()
        baslangic = target_date - timedelta(days=6)
        
        siparisler = conn.execute('''
            SELECT s.id, s.siparis_no, s.masa_id, s.toplam_tutar, s.odeme_yontemi, 
                   s.created_at, s.completed_at,
                   m.masa_no
            FROM siparisler s
            JOIN masalar m ON s.masa_id = m.id
            WHERE DATE(s.completed_at) BETWEEN ? AND ? AND s.durum = 'completed' AND s.siparis_no IS NOT NULL
            ORDER BY s.completed_at DESC
        ''', (baslangic, target_date)).fetchall()
        
        # Haftalık tutarları veritabanından doğrudan hesapla
        rapor = conn.execute('''
            SELECT 
                COALESCE(SUM(CASE WHEN odeme_yontemi = 'nakit' AND toplam_tutar > 0 THEN toplam_tutar ELSE 0 END), 0) as nakit_gelir,
                COALESCE(SUM(CASE WHEN odeme_yontemi = 'kart' AND toplam_tutar > 0 THEN toplam_tutar ELSE 0 END), 0) as kart_gelir,
                COALESCE(SUM(CASE WHEN toplam_tutar > 0 THEN toplam_tutar ELSE 0 END), 0) as toplam_gelir
            FROM siparisler
            WHERE DATE(completed_at) BETWEEN ? AND ? AND durum = 'completed' AND siparis_no IS NOT NULL
        ''', (baslangic, target_date)).fetchone()
        
        tarih_baslik = f"Haftalık Rapor - {baslangic} ile {target_date}"
        
    else:  # aylik
        # Belirtilen ayın tamamı
        target_date = datetime.strptime(tarih, '%Y-%m-%d').date()
        baslangic = target_date.replace(day=1)
        if target_date.month == 12:
            bitis = target_date.replace(year=target_date.year + 1, month=1, day=1) - timedelta(days=1)
        else:
            bitis = target_date.replace(month=target_date.month + 1, day=1) - timedelta(days=1)
        
        siparisler = conn.execute('''
            SELECT s.id, s.siparis_no, s.masa_id, s.toplam_tutar, s.odeme_yontemi, 
                   s.created_at, s.completed_at,
                   m.masa_no
            FROM siparisler s
            JOIN masalar m ON s.masa_id = m.id
            WHERE DATE(s.completed_at) BETWEEN ? AND ? AND s.durum = 'completed' AND s.siparis_no IS NOT NULL
            ORDER BY s.completed_at DESC
        ''', (baslangic, bitis)).fetchall()
        
        # Aylık tutarları veritabanından doğrudan hesapla
        rapor = conn.execute('''
            SELECT 
                COALESCE(SUM(CASE WHEN odeme_yontemi = 'nakit' AND toplam_tutar > 0 THEN toplam_tutar ELSE 0 END), 0) as nakit_gelir,
                COALESCE(SUM(CASE WHEN odeme_yontemi = 'kart' AND toplam_tutar > 0 THEN toplam_tutar ELSE 0 END), 0) as kart_gelir,
                COALESCE(SUM(CASE WHEN toplam_tutar > 0 THEN toplam_tutar ELSE 0 END), 0) as toplam_gelir
            FROM siparisler
            WHERE DATE(completed_at) BETWEEN ? AND ? AND durum = 'completed' AND siparis_no IS NOT NULL
        ''', (baslangic, bitis)).fetchone()
        
        tarih_baslik = f"Aylık Rapor - {baslangic.strftime('%B %Y')}"
    
    # Her siparişin ürünlerini al
    siparisler_detay = []
    for siparis in siparisler:
        s_dict = dict(siparis)
        
        urunler = conn.execute('''
            SELECT ad, miktar, birim_fiyat 
            FROM siparis_urunler 
            WHERE siparis_id = ?
        ''', (siparis['id'],)).fetchall()
        
        s_dict['urunler'] = [dict(u) for u in urunler]
        siparisler_detay.append(s_dict)
    
    # Giderleri hesapla
    if tip == 'gunluk':
        giderler = conn.execute(
            "SELECT SUM(tutar) as toplam FROM giderler WHERE tarih = ?",
            (tarih,)
        ).fetchone()
    elif tip == 'haftalik':
        giderler = conn.execute(
            "SELECT SUM(tutar) as toplam FROM giderler WHERE tarih BETWEEN ? AND ?",
            (baslangic, target_date)
        ).fetchone()
    else:  # aylik
        giderler = conn.execute(
            "SELECT SUM(tutar) as toplam FROM giderler WHERE tarih BETWEEN ? AND ?",
            (baslangic, bitis)
        ).fetchone()
    
    toplam_gider = giderler['toplam'] if giderler and giderler['toplam'] else 0
    
    # rapor_dict'i oluştur (ÖNCE)
    rapor_dict = dict(rapor) if rapor else {'nakit_gelir': 0, 'kart_gelir': 0, 'toplam_gelir': 0}
    
    # Kar hesapla (gelir - gider)
    toplam_gelir = rapor_dict.get('toplam_gelir', 0) or 0
    toplam_kar = toplam_gelir - toplam_gider
    
    conn.close()
    
    return jsonify({
        'tarih': tarih,
        'tarih_baslik': tarih_baslik,
        'tip': tip,
        'rapor': rapor_dict,
        'toplam_gider': toplam_gider,
        'toplam_kar': toplam_kar,
        'siparisler': siparisler_detay,
        'toplam_siparis_sayisi': len(siparisler_detay)
    })

# HTML FrontEnd
HTML_CONTENT = """
<!DOCTYPE html>
<html lang="tr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Dönerci Yönetim Sistemi</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 10px;
            color: #333;
            font-size: 14px;
            overflow-x: hidden;
        }

        .container {
            max-width: 100%;
            margin: 0 auto;
            width: 100%;
        }

        header {
            text-align: center;
            color: white;
            margin-bottom: 20px;
        }

        h1 {
            font-size: 2em;
            margin-bottom: 5px;
            text-shadow: 2px 2px 8px rgba(0,0,0,0.3);
        }

        .page {
            display: none;
        }

        .page.active {
            display: block;
        }

        .main-menu {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 12px;
        }

        .menu-card {
            background: white;
            border-radius: 12px;
            padding: 30px 20px;
            text-align: center;
            box-shadow: 0 10px 35px rgba(0,0,0,0.15);
            transition: all 0.3s;
            cursor: pointer;
            min-height: 200px;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
        }

        .menu-card:hover {
            transform: translateY(-5px);
            box-shadow: 0 20px 50px rgba(0,0,0,0.25);
            background: linear-gradient(135deg, #f0f0ff 0%, #f9f9ff 100%);
        }

        .menu-card h2 {
            font-size: 2.5em;
            margin-bottom: 10px;
        }

        .menu-card h3 {
            font-size: 1.1em;
            color: #667eea;
            margin-bottom: 8px;
        }

        .btn {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            padding: 12px 30px;
            border-radius: 25px;
            font-size: 1em;
            cursor: pointer;
            transition: all 0.3s;
            font-weight: 600;
        }

        .btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 25px rgba(102, 126, 234, 0.5);
        }

        .page-title {
            background: white;
            padding: 8px 15px;
            border-radius: 10px;
            margin-bottom: 12px;
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .page-title h1 {
            color: #667eea;
            font-size: 1.2em;
            text-shadow: none;
            margin: 0;
        }

        .panel {
            background: white;
            border-radius: 12px;
            padding: 15px;
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
        }

        .stok-table {
            width: 100%;
            border-collapse: collapse;
            background: white;
            border-radius: 10px;
            overflow: hidden;
            font-size: 0.9em;
        }

        .stok-table thead {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
        }

        .stok-table th, .stok-table td {
            padding: 8px 10px;
            text-align: left;
            border-bottom: 1px solid #eee;
        }

        .stok-table tbody tr:hover {
            background: #f8f9fa;
        }

        .form-group {
            margin-bottom: 12px;
        }

        .form-group label {
            display: block;
            margin-bottom: 6px;
            color: #333;
            font-weight: 600;
            font-size: 0.95em;
        }

        .form-group input, .form-group select, .form-group textarea {
            width: 100%;
            padding: 8px;
            border: 2px solid #ddd;
            border-radius: 8px;
            font-size: 0.95em;
            font-family: inherit;
        }

        .form-group input:focus, .form-group select:focus, .form-group textarea:focus {
            outline: none;
            border-color: #667eea;
            box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
        }

        .btn-secondary {
            background: #6c757d;
        }

        .btn-success {
            background: #51cf66;
        }

        .btn-danger {
            background: #ff6b6b;
            padding: 5px 10px;
            font-size: 0.85em;
        }

        .btn-info {
            background: #0dcaf0;
            padding: 5px 10px;
            font-size: 0.85em;
        }

        .btn-urun {
            background: white;
            color: #667eea;
            border: 2px solid #667eea;
            padding: 10px 15px;
            font-size: 0.9em;
            border-radius: 10px;
            transition: all 0.3s;
            cursor: pointer;
            font-weight: 600;
        }

        .btn-urun:hover {
            background: #667eea;
            color: white;
            transform: translateY(-3px);
        }

        .stok-form {
            background: #f8f9fa;
            padding: 20px;
            border-radius: 10px;
            margin-bottom: 30px;
        }

        .stok-form h3 {
            color: #667eea;
            margin-bottom: 15px;
        }

        .loading {
            text-align: center;
            padding: 20px;
            color: #667eea;
            font-weight: bold;
        }

        .masa-grid {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 15px;
        }

        .masa-card {
            border-radius: 15px;
            padding: 25px;
            text-align: center;
            cursor: pointer;
            transition: all 0.3s;
            color: white;
            font-weight: bold;
            box-shadow: 0 5px 15px rgba(0,0,0,0.2);
        }

        .masa-card:hover {
            transform: translateY(-10px);
            box-shadow: 0 15px 35px rgba(0,0,0,0.3);
        }

        .masa-card.empty {
            background: linear-gradient(135deg, #51cf66 0%, #40c057 100%);
        }

        .masa-card.occupied {
            background: linear-gradient(135deg, #ff6b6b 0%, #ee5a52 100%);
        }

        .masa-no {
            font-size: 1.8em;
            margin-bottom: 10px;
        }

        .masa-status {
            font-size: 0.9em;
            margin-bottom: 10px;
            opacity: 0.9;
        }

        .masa-total {
            font-size: 1.4em;
        }

        .siparis-item {
            background: rgba(255,255,255,0.1);
            padding: 10px;
            border-radius: 8px;
            margin-bottom: 8px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 10px;
        }

        .siparis-item-info {
            flex: 1;
        }

        .siparis-item-ad {
            font-weight: bold;
            margin-bottom: 3px;
        }

        .siparis-item-detay {
            font-size: 0.85em;
            opacity: 0.9;
        }

        .siparis-item-controls {
            display: flex;
            gap: 8px;
            align-items: center;
        }

        .btn-qty {
            background: rgba(255,255,255,0.2);
            color: white;
            border: 2px solid white;
            padding: 4px 8px;
            border-radius: 5px;
            cursor: pointer;
            font-size: 0.9em;
            font-weight: bold;
            transition: all 0.2s;
            width: 32px;
            height: 32px;
            display: flex;
            align-items: center;
            justify-content: center;
        }

        .btn-qty:hover {
            background: rgba(255,255,255,0.3);
            transform: scale(1.1);
        }

        .btn-qty-minus:hover {
            background: #ff6b6b;
            border-color: #ff6b6b;
        }

        .qty-display {
            min-width: 30px;
            text-align: center;
            font-weight: bold;
            font-size: 0.95em;
        }

        @media (max-width: 1200px) {
            .masa-grid {
                grid-template-columns: repeat(3, 1fr);
            }
        }

        @media (max-width: 768px) {
            .masa-grid {
                grid-template-columns: repeat(2, 1fr);
            }
            
            h1 {
                font-size: 2em;
            }
            
            .page-title {
                flex-direction: column;
                gap: 15px;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <!-- ANA MENU -->
        <div id="anaMenu" class="page active">
            <header>
                <h1>🍢 Dönerci Yönetim Sistemi</h1>
                <p style="color: white; font-size: 1.2em;">Modern Veritabanı ile Profesyonel İşletme Yönetimi</p>
            </header>

            <div class="main-menu">
                <div class="menu-card" id="menu-masalar">
                    <h2>📋</h2>
                    <h3>Masa Yönetimi</h3>
                    <p>Masaları seçin ve sipariş alın</p>
                </div>

                <div class="menu-card" id="menu-rapor">
                    <h2>📊</h2>
                    <h3>Günlük Rapor</h3>
                    <p>Kâr-zarar raporunu görün</p>
                </div>

                <div class="menu-card" id="menu-stok">
                    <h2>📦</h2>
                    <h3>Stok Yönetimi</h3>
                    <p>Ürün ve stok yönetin</p>
                </div>

                <div class="menu-card" id="menu-giderler">
                    <h2>💸</h2>
                    <h3>Gideri Yönet</h3>
                    <p>Gider ve maliyetleri kaydedin</p>
                </div>
            </div>
        </div>

        <!-- STOK SAYFASI -->
        <div id="stok" class="page">
            <div class="page-title">
                <h1>📦 Stok Yönetimi</h1>
                <button class="btn btn-secondary" onclick="goToPage('anaMenu')">← Ana Menü</button>
            </div>

            <div class="panel">
                <!-- KATEGORİ EKLEME PANELI -->
                <div class="stok-form" style="margin-bottom: 15px;">
                    <h3 style="font-size: 1em; margin-bottom: 8px;">➕ Yeni Kategori Ekle</h3>
                    <div style="display: flex; gap: 10px;">
                        <input type="text" id="yeniKategoriAd" placeholder="Kategori adını girin (örn: Et, Tavuk...)" style="flex: 1; padding: 8px; font-size: 0.9em; border: 1px solid #ddd; border-radius: 4px;">
                        <button class="btn btn-success" onclick="yeniKategoriEkle()" style="padding: 8px 15px; font-size: 0.9em;">
                            ✅ Kategori Ekle
                        </button>
                    </div>
                </div>

                <!-- KATEGORİLER (ACCORDION) -->
                <div id="kategorilerContainer" class="loading">Kategoriler yükleniyor...</div>
            </div>
        </div>

        <!-- RAPOR SAYFASI -->
        <div id="rapor" class="page">
            <div class="page-title">
                <h1>📊 Günlük Rapor</h1>
                <button class="btn btn-secondary" onclick="goToPage('anaMenu')">← Ana Menü</button>
            </div>

            <!-- FİLTRELER -->
            <div class="panel" style="margin-bottom: 10px; padding: 8px 12px;">
                <div style="display: grid; grid-template-columns: 1fr 1fr 1fr 1fr; gap: 8px;">
                    <div class="form-group" style="margin-bottom: 0;">
                        <label style="margin-bottom: 4px; font-size: 0.8em;">📅 Tarih Seç</label>
                        <input type="date" id="raporTarihi" value="" style="padding: 6px; font-size: 0.9em;">
                    </div>
                    
                    <div class="form-group" style="margin-bottom: 0;">
                        <label style="margin-bottom: 4px; font-size: 0.8em;">📊 Rapor Tipi</label>
                        <select id="raporTipi" style="width: 100%; padding: 6px; border-radius: 6px; border: 2px solid #ddd; font-size: 0.9em;">
                            <option value="gunluk">📅 Günlük</option>
                            <option value="haftalik">📆 Haftalık</option>
                            <option value="aylik">📋 Aylık</option>
                        </select>
                    </div>

                    <div style="display: flex; align-items: flex-end;">
                        <button class="btn btn-success" onclick="loadRapor()" style="width: 100%; padding: 6px; font-size: 0.9em;">
                            🔍 Raporu Yükle
                        </button>
                    </div>

                    <div style="display: flex; align-items: flex-end; gap: 8px;">
                        <button class="btn btn-secondary" onclick="oncekiGun()" style="flex: 1; padding: 6px; font-size: 0.85em;">⬅️ Önceki</button>
                        <button class="btn btn-secondary" onclick="sonrakiGun()" style="flex: 1; padding: 6px; font-size: 0.85em;">Sonraki ➡️</button>
                    </div>
                </div>
            </div>

            <div style="display: grid; grid-template-columns: 1fr 280px; gap: 12px; font-size: 0.92em;">
                <!-- DETAY TABLO -->
                <div class="panel">
                    <h2 id="raporBaslik" style="color: #667eea; margin-bottom: 12px; font-size: 1.3em;">📋 Günün Siparişleri</h2>
                    <div id="raporDetayContainer" class="loading">Rapor yükleniyor...</div>
                </div>

                <!-- ÖZET PANEL -->
                <div class="panel" style="background: linear-gradient(135deg, #ffd700 0%, #ffed4e 100%); color: #333; height: fit-content; position: sticky; top: 10px;">
                    <h3 style="color: #333; margin-bottom: 10px; font-size: 1.1em;">💰 Rapor Özeti</h3>
                    
                    <!-- NAKIT GELİR -->
                    <div style="background: rgba(255,255,255,0.7); border-radius: 8px; padding: 10px; margin-bottom: 8px; border-left: 4px solid #51cf66;">
                        <p style="color: #666; margin-bottom: 3px; font-size: 0.8em;">💵 Nakit Gelir</p>
                        <p style="font-size: 1.4em; font-weight: bold;" id="nakit-gelir">0.00₺</p>
                    </div>

                    <!-- KART GELİR -->
                    <div style="background: rgba(255,255,255,0.7); border-radius: 8px; padding: 10px; margin-bottom: 8px; border-left: 4px solid #0dcaf0;">
                        <p style="color: #666; margin-bottom: 3px; font-size: 0.8em;">💳 Kart Gelir</p>
                        <p style="font-size: 1.4em; font-weight: bold;" id="kart-gelir">0.00₺</p>
                    </div>

                    <!-- GİDERLER BAŞLIGI -->
                    <div style="border-top: 2px solid rgba(0,0,0,0.1); padding-top: 8px; margin-bottom: 8px;">
                        <p style="color: #666; font-size: 0.75em; text-align: center; font-weight: bold;">━ GİDERLER ━</p>
                    </div>

                    <!-- NAKIT GİDER -->
                    <div style="background: rgba(255,255,255,0.7); border-radius: 8px; padding: 10px; margin-bottom: 8px; border-left: 4px solid #ff6b6b;">
                        <p style="color: #666; margin-bottom: 3px; font-size: 0.8em;">💸 Toplam Gider</p>
                        <p style="font-size: 1.4em; font-weight: bold;" id="toplam-gider">0.00₺</p>
                    </div>

                    <!-- NET KAR BAŞLIGI -->
                    <div style="border-top: 2px solid rgba(0,0,0,0.2); padding-top: 8px; margin-bottom: 8px;">
                        <p style="color: #333; font-size: 0.75em; text-align: center; font-weight: bold; text-transform: uppercase;">═ NET KÂR ═</p>
                    </div>

                    <!-- NET KAR -->
                    <div style="background: #fff; border-radius: 8px; padding: 10px; border: 2px solid #333; margin-bottom: 8px;">
                        <p style="color: #666; margin-bottom: 3px; font-size: 0.8em; text-align: center;">🏆 NET KAR</p>
                        <p style="font-size: 1.6em; font-weight: bold; text-align: center;" id="net-kar">0.00₺</p>
                    </div>

                    <div style="background: rgba(0,0,0,0.1); border-radius: 8px; padding: 8px; text-align: center;">
                        <p style="font-size: 0.8em; color: #666; margin-bottom: 3px;">Sipariş Sayısı</p>
                        <p style="font-size: 1.4em; font-weight: bold;" id="siparis-sayisi">0</p>
                    </div>
                </div>
            </div>
        </div>

        <!-- MASALAR SAYFASI -->
        <div id="masalar" class="page">
            <div class="page-title">
                <h1>🍽️ Masa Seçimi</h1>
                <button class="btn btn-secondary" onclick="goToPage('anaMenu')">← Ana Menü</button>
            </div>

            <div class="panel">
                <div class="masa-grid" id="masaGrid">
                    <div class="loading">Masalar yükleniyor...</div>
                </div>
            </div>
        </div>

        <!-- GİDER YÖNETIMI SAYFASI -->
        <div id="giderler" class="page">
            <div class="page-title">
                <h1>💸 Gideri Yönet</h1>
                <button class="btn btn-secondary" onclick="goToPage('anaMenu')">← Ana Menü</button>
            </div>

            <div class="panel">
                <div class="stok-form" style="margin-bottom: 15px;">
                    <h3 style="font-size: 1em; margin-bottom: 8px;">➕ Yeni Gider Ekle</h3>
                    <div class="form-group">
                        <label style="font-size: 0.8em; margin-bottom: 4px;">Tarih</label>
                        <input type="date" id="giderTarihi" style="padding: 6px; font-size: 0.9em;">
                    </div>
                    <div class="form-group">
                        <label style="font-size: 0.8em; margin-bottom: 4px;">Açıklama</label>
                        <input type="text" id="giderAciklama" placeholder="Giderin açıklaması (ör: Mal Alımı, Kira, etc.)" style="padding: 6px; font-size: 0.9em;">
                    </div>
                    <div class="form-group">
                        <label style="font-size: 0.8em; margin-bottom: 4px;">Kategori</label>
                        <select id="giderKategori" style="padding: 6px; font-size: 0.9em;">
                            <option value="Mal Alımı">Mal Alımı</option>
                            <option value="Kira">Kira</option>
                            <option value="Elektrik">Elektrik</option>
                            <option value="Su">Su</option>
                            <option value="Gaz">Gaz</option>
                            <option value="Telefon">Telefon</option>
                            <option value="Personel">Personel Ücretleri</option>
                            <option value="Diğer">Diğer</option>
                        </select>
                    </div>
                    <div class="form-group">
                        <label style="font-size: 0.8em; margin-bottom: 4px;">Tutar (₺)</label>
                        <input type="number" id="giderTutar" placeholder="0.00" step="0.01" style="padding: 6px; font-size: 0.9em;">
                    </div>
                    <button class="btn btn-success" onclick="yeniGiderEkle()" style="width: 100%; padding: 8px; font-size: 0.9em;">
                        ✅ Gider Ekle
                    </button>
                </div>

                <h3 style="color: #667eea; margin-bottom: 10px; font-size: 1em;">📋 Giderler</h3>
                <div id="giderListesi" class="loading">Giderler yükleniyor...</div>
            </div>
        </div>

        <!-- SİPARİŞ SAYFASI -->
        <div id="siparis" class="page">
            <div class="page-title">
                <div>
                    <h1 id="masaBaslik">🍽️ Masa 1</h1>
                    <p id="masaTarihSaat" style="color: #667eea; font-size: 0.9em; margin: 0;">📅 Tarih: - ⏰ Saat: -</p>
                </div>
                <div style="display: flex; gap: 10px;">
                    <button class="btn btn-secondary" onclick="goToPage('masalar')">← Masalara Dön</button>
                    <button class="btn btn-secondary" onclick="goToPage('anaMenu')">🏠 Ana Menü</button>
                </div>
            </div>

            <div style="display: grid; grid-template-columns: 1fr 320px; gap: 12px; margin-bottom: 12px; font-size: 0.92em;">
                <!-- ÜRÜN SEÇİMİ VE NOT -->
                <div>
                    <div class="panel">
                        <h3 style="color: #667eea; margin-bottom: 10px; font-size: 1.1em;">➕ Ürün Ekle</h3>
                        <div style="margin-bottom: 10px;">
                            <label style="display: block; margin-bottom: 6px; font-weight: 600; font-size: 0.9em;">Kategori Filtresi:</label>
                            <select id="kategoriFilter" onchange="loadUrunButonlari()" style="width: 100%; padding: 8px; border: 2px solid #ddd; border-radius: 8px; font-size: 0.9em;">
                                <option value="">Tüm Ürünler</option>
                                <option value="Tavuk">🍗 Tavuk</option>
                                <option value="Et">🥩 Et</option>
                                <option value="İçecek">🥤 İçecek</option>
                                <option value="Yan">🍟 Yan Ürün</option>
                                <option value="Diğer">📦 Diğer</option>
                            </select>
                        </div>
                        <div style="display: grid; grid-template-columns: repeat(auto-fill, minmax(100px, 1fr)); gap: 8px;" id="urunButtons">
                            <div class="loading">Ürünler yükleniyor...</div>
                        </div>
                    </div>

                    <div class="panel" style="margin-top: 12px;">
                        <h3 style="color: #667eea; margin-bottom: 10px; font-size: 1.1em;">📝 Masa Notu</h3>
                        <textarea id="masaNotu" placeholder="Müşteri istekleri veya özel notlar..." style="width: 100%; padding: 8px; border: 2px solid #ddd; border-radius: 8px; font-size: 0.9em; resize: vertical; height: 60px;"></textarea>
                        <button class="btn btn-success" onclick="masaNotuKaydet()" style="width: 100%; margin-top: 8px; padding: 8px; font-size: 0.9em;">💾 Notu Kaydet</button>
                    </div>
                </div>

                <!-- SİPARİŞ ÖZETI -->
                <div class="panel" style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; height: fit-content; position: sticky; top: 10px;">
                    <h3 style="margin-bottom: 10px; color: white; font-size: 1.1em;">📋 Sipariş Özeti</h3>

                    <div id="siparisList" style="background: rgba(255,255,255,0.1); border-radius: 8px; padding: 10px; min-height: 150px; max-height: 250px; overflow-y: auto; margin-bottom: 10px; font-size: 0.9em;">
                        <p style="text-align: center; color: #ccc; font-size: 0.85em;">Sipariş boş</p>
                    </div>

                    <div style="background: rgba(255,255,255,0.15); border-radius: 8px; padding: 10px; font-size: 0.9em;">
                        <div style="display: flex; justify-content: space-between; margin-bottom: 10px; font-size: 1em; border-bottom: 2px solid rgba(255,255,255,0.3); padding-bottom: 8px;">
                            <span>💰 Toplam:</span>
                            <span id="toplamTutar" style="font-weight: bold;">0.00₺</span>
                        </div>

                        <div style="margin-bottom: 8px;">
                            <label style="display: block; margin-bottom: 6px; font-size: 0.8em; font-weight: 600;">Ödeme Yöntemi:</label>
                            <select id="odemeYontemi" style="width: 100%; padding: 6px; border-radius: 6px; border: none; background: white; color: #333; font-weight: 600; font-size: 0.9em;">
                                <option value="nakit">💵 Nakit</option>
                                <option value="kart">💳 Kart</option>
                            </select>
                        </div>

                        <div style="margin-bottom: 8px;">
                            <label style="display: block; margin-bottom: 6px; font-size: 0.8em; font-weight: 600;">Ödenen Tutar (₺):</label>
                            <input type="number" id="odenmisTutar" placeholder="0.00" step="0.01" style="width: 100%; padding: 6px; border-radius: 6px; border: none; background: white; color: #333; font-size: 0.9em;">
                        </div>

                        <button class="btn btn-success" onclick="odemeYap()" style="width: 100%; padding: 8px; background: #51cf66; font-weight: 700; font-size: 0.95em;">✅ Ödeme Al</button>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script>
        const API_URL = '/api';
        let siparisId = null;
        let masaId = null;

        // Menu kartlarına click listener'ları ekle
        document.addEventListener('DOMContentLoaded', function() {
            document.getElementById('menu-masalar')?.addEventListener('click', () => window.goToPage('masalar'));
            document.getElementById('menu-rapor')?.addEventListener('click', () => window.goToPage('rapor'));
            document.getElementById('menu-stok')?.addEventListener('click', () => window.goToPage('stok'));
            document.getElementById('menu-giderler')?.addEventListener('click', () => window.goToPage('giderler'));
        });

        window.goToPage = function(pageId) {
            document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
            document.getElementById(pageId).classList.add('active');

            if (pageId === 'stok') {
                loadStok();
            } else if (pageId === 'rapor') {
                // Bugünün tarihini input'a koy
                const today = new Date().toISOString().split('T')[0];
                document.getElementById('raporTarihi').value = today;
                loadRapor();
            } else if (pageId === 'masalar') {
                loadMasalar();
            } else if (pageId === 'siparis') {
                loadSiparis();
            } else if (pageId === 'giderler') {
                loadGiderler();
            }
        };

        // Açık olan kategorileri hatırla
        let acikKategoriler = {};

        async function loadStok() {
            try {
                const response = await fetch(API_URL + '/urunler');
                const urunler = await response.json();

                // Ürünleri kategoriye göre grupla
                const kategoriler = {};
                urunler.forEach(u => {
                    if (!kategoriler[u.kategori]) {
                        kategoriler[u.kategori] = [];
                    }
                    kategoriler[u.kategori].push(u);
                });

                let html = '';
                for (const [kat, urunList] of Object.entries(kategoriler)) {
                    const isOpen = acikKategoriler[kat] ? 'block' : 'none';
                    const icon = acikKategoriler[kat] ? '▲' : '▼';
                    
                    html += `
                        <div style="margin-bottom: 10px; border: 1px solid #ddd; border-radius: 8px; overflow: hidden;">
                            <!-- Kategori Başlığı (Accordion) -->
                            <div onclick="toggleKategori(this, '${kat}')" style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 12px 15px; cursor: pointer; display: flex; justify-content: space-between; align-items: center; user-select: none;">
                                <div style="display: flex; align-items: center; gap: 10px;">
                                    <span style="font-weight: bold; font-size: 1em;">📁 ${kat}</span>
                                    <span style="background: rgba(255,255,255,0.3); padding: 2px 8px; border-radius: 12px; font-size: 0.85em;">${urunList.length} ürün</span>
                                </div>
                                <span style="font-size: 1.2em;">${icon}</span>
                            </div>

                            <!-- Kategori İçeriği (Gizli) -->
                            <div class="kategori-content" style="display: ${isOpen}; background: #f9f9f9; padding: 15px;">
                                <!-- Ürün Ekleme Paneli -->
                                <div style="background: white; padding: 12px; border-radius: 6px; margin-bottom: 12px; border: 1px dashed #667eea;">
                                    <h4 style="color: #667eea; margin: 0 0 8px 0; font-size: 0.9em;">➕ ${kat} kategorisine ürün ekle</h4>
                                    <div style="display: flex; gap: 8px;">
                                        <input type="text" placeholder="Ürün adı" class="urun-ad-input" style="flex: 1; padding: 6px; font-size: 0.85em; border: 1px solid #ddd; border-radius: 4px;">
                                        <input type="number" placeholder="Fiyat" step="0.01" class="urun-fiyat-input" style="width: 80px; padding: 6px; font-size: 0.85em; border: 1px solid #ddd; border-radius: 4px;">
                                        <button onclick="urunuKategoriyeEkle('${kat}', this)" style="background: #51cf66; color: white; border: none; padding: 6px 12px; border-radius: 4px; cursor: pointer; font-size: 0.85em;">✅ Ekle</button>
                                    </div>
                                </div>

                                <!-- Ürünler Tablosu -->
                                <table style="width: 100%; border-collapse: collapse;">
                                    <thead>
                                        <tr style="background: #f0f0f0; border-bottom: 1px solid #ddd;">
                                            <th style="padding: 8px; text-align: left; font-size: 0.85em;">Ürün Adı</th>
                                            <th style="padding: 8px; text-align: right; font-size: 0.85em;">Fiyat</th>
                                            <th style="padding: 8px; text-align: center; font-size: 0.85em;">İşlemler</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        ${urunList.map(u => `
                                            <tr style="border-bottom: 1px solid #eee;">
                                                <td style="padding: 8px; font-size: 0.9em;">${u.ad}</td>
                                                <td style="padding: 8px; text-align: right; font-size: 0.9em; font-weight: bold;">${u.fiyat.toFixed(2)}₺</td>
                                                <td style="padding: 8px; text-align: center;">
                                                    <button onclick="editUrunFiyat(${u.id}, '${u.ad}', ${u.fiyat})" style="background: #667eea; color: white; border: none; padding: 4px 8px; border-radius: 4px; cursor: pointer; font-size: 0.8em; margin-right: 4px;">✏️ Düzenle</button>
                                                    <button onclick="deleteUrun(${u.id})" style="background: #ff6b6b; color: white; border: none; padding: 4px 8px; border-radius: 4px; cursor: pointer; font-size: 0.8em;">🗑️ Sil</button>
                                                </td>
                                            </tr>
                                        `).join('')}
                                    </tbody>
                                </table>
                            </div>
                        </div>
                    `;
                }

                document.getElementById('kategorilerContainer').innerHTML = html;
            } catch (error) {
                console.error('Hata:', error);
                document.getElementById('kategorilerContainer').innerHTML = '<p style="color: red;">Veri yüklenemedi!</p>';
            }
        }

        function toggleKategori(element, kategori) {
            const content = element.nextElementSibling;
            const icon = element.querySelector('span:last-child');
            
            if (content.style.display === 'none') {
                content.style.display = 'block';
                icon.textContent = '▲';
                acikKategoriler[kategori] = true;
            } else {
                content.style.display = 'none';
                icon.textContent = '▼';
                acikKategoriler[kategori] = false;
            }
        }

        function showSuccessModal(title, message) {
            const modal = `
                <div id="successModalOverlay" style="position: fixed; top: 0; left: 0; right: 0; bottom: 0; background: rgba(0,0,0,0.7); display: flex; align-items: center; justify-content: center; z-index: 10000;" onclick="if(event.target.id==='successModalOverlay') closeSuccessModal()">
                    <div style="background: white; border-radius: 15px; padding: 30px; max-width: 400px; box-shadow: 0 20px 60px rgba(0,0,0,0.3); text-align: center;" onclick="event.stopPropagation()">
                        <div style="font-size: 3em; margin-bottom: 15px;">✅</div>
                        <h2 style="color: #333; margin: 0 0 10px 0; font-size: 1.3em;">${title}</h2>
                        <p style="color: #666; margin: 0 0 20px 0; font-size: 0.95em;">${message}</p>
                        <button onclick="closeSuccessModal()" style="padding: 12px 30px; background: #51cf66; color: white; border: none; border-radius: 8px; cursor: pointer; font-weight: bold; font-size: 0.95em;">👍 Tamam</button>
                    </div>
                </div>
            `;
            document.body.insertAdjacentHTML('beforeend', modal);
        }

        function closeSuccessModal() {
            const modal = document.getElementById('successModalOverlay');
            if (modal) {
                modal.remove();
            }
        }

        function showErrorModal(title, message) {
            const modal = `
                <div id="errorModalOverlay" style="position: fixed; top: 0; left: 0; right: 0; bottom: 0; background: rgba(0,0,0,0.7); display: flex; align-items: center; justify-content: center; z-index: 10000;" onclick="if(event.target.id==='errorModalOverlay') closeErrorModal()">
                    <div style="background: white; border-radius: 15px; padding: 30px; max-width: 400px; box-shadow: 0 20px 60px rgba(0,0,0,0.3); text-align: center;" onclick="event.stopPropagation()">
                        <div style="font-size: 3em; margin-bottom: 15px;">❌</div>
                        <h2 style="color: #333; margin: 0 0 10px 0; font-size: 1.3em;">${title}</h2>
                        <p style="color: #666; margin: 0 0 20px 0; font-size: 0.95em;">${message}</p>
                        <button onclick="closeErrorModal()" style="padding: 12px 30px; background: #ff6b6b; color: white; border: none; border-radius: 8px; cursor: pointer; font-weight: bold; font-size: 0.95em;">👍 Tamam</button>
                    </div>
                </div>
            `;
            document.body.insertAdjacentHTML('beforeend', modal);
        }

        function closeErrorModal() {
            const modal = document.getElementById('errorModalOverlay');
            if (modal) {
                modal.remove();
            }
        }

        async function yeniKategoriEkle() {
            const ad = document.getElementById('yeniKategoriAd').value.trim();
            
            if (!ad) {
                showErrorModal('Hata', 'Lütfen kategori adı girin!');
                return;
            }

            showSuccessModal('Kategori Hazır', `"${ad}" kategorisi hazırlandı! Şimdi bu kategoriye ürünler ekleyebilirsiniz.`);
            document.getElementById('yeniKategoriAd').value = '';
            acikKategoriler[ad] = true; // Yeni kategoriyi otomatik aç
            loadStok();
        }

        async function urunuKategoriyeEkle(kategori, button) {
            const container = button.closest('div');
            const ad = container.querySelector('.urun-ad-input').value.trim();
            const fiyat = parseFloat(container.querySelector('.urun-fiyat-input').value);

            if (!ad || !fiyat || fiyat <= 0) {
                showErrorModal('Hata', 'Lütfen geçerli ürün adı ve fiyat girin!');
                return;
            }

            try {
                const response = await fetch(API_URL + '/urunler', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ ad, kategori, fiyat })
                });

                if (response.ok) {
                    showSuccessModal('Ürün Eklendi', `"${ad}" başarıyla eklendi!`);
                    container.querySelector('.urun-ad-input').value = '';
                    container.querySelector('.urun-fiyat-input').value = '';
                    loadStok();
                } else {
                    showErrorModal('Hata', 'Ürün eklenemedi!');
                }
            } catch (error) {
                console.error('Hata:', error);
                showErrorModal('Bağlantı Hatası', 'Sunucuya bağlanılamadı!');
            }
        }

        async function editUrunFiyat(id, ad, fiyat) {
            // Fiyat düzenleme modali
            const modal = `
                <div id="editModalOverlay" style="position: fixed; top: 0; left: 0; right: 0; bottom: 0; background: rgba(0,0,0,0.7); display: flex; align-items: center; justify-content: center; z-index: 10000;" onclick="if(event.target.id==='editModalOverlay') closeEditModal()">
                    <div style="background: white; border-radius: 15px; padding: 30px; max-width: 400px; box-shadow: 0 20px 60px rgba(0,0,0,0.3);" onclick="event.stopPropagation()">
                        <h2 style="color: #333; margin: 0 0 15px 0; font-size: 1.3em;">✏️ ${ad} Fiyatını Düzenle</h2>
                        <input type="number" id="editFiyatInput" value="${fiyat}" step="0.01" style="width: 100%; padding: 10px; font-size: 1em; border: 1px solid #ddd; border-radius: 8px; margin-bottom: 15px;">
                        <div style="display: flex; gap: 10px;">
                            <button onclick="saveEditUrunFiyat(${id}, '${ad}')" style="flex: 1; padding: 12px; background: #51cf66; color: white; border: none; border-radius: 8px; cursor: pointer; font-weight: bold; font-size: 0.95em;">💾 Kaydet</button>
                            <button onclick="closeEditModal()" style="flex: 1; padding: 12px; background: #667eea; color: white; border: none; border-radius: 8px; cursor: pointer; font-weight: bold; font-size: 0.95em;">✕ İptal</button>
                        </div>
                    </div>
                </div>
            `;
            document.body.insertAdjacentHTML('beforeend', modal);
            document.getElementById('editFiyatInput').focus();
        }

        function closeEditModal() {
            const modal = document.getElementById('editModalOverlay');
            if (modal) {
                modal.remove();
            }
        }

        async function saveEditUrunFiyat(id, ad) {
            const yeniFiyat = parseFloat(document.getElementById('editFiyatInput').value);

            if (!yeniFiyat || yeniFiyat <= 0) {
                showErrorModal('Hata', 'Lütfen geçerli bir fiyat girin!');
                return;
            }

            try {
                const response = await fetch(API_URL + '/urunler/' + id, {
                    method: 'PUT',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ fiyat: yeniFiyat })
                });

                if (response.ok) {
                    closeEditModal();
                    showSuccessModal('Fiyat Güncellendi', `"${ad}" fiyatı ${yeniFiyat.toFixed(2)}₺ olarak güncellendi!`);
                    loadStok();
                } else {
                    showErrorModal('Hata', 'Fiyat güncellenemedi!');
                }
            } catch (error) {
                console.error('Hata:', error);
                showErrorModal('Bağlantı Hatası', 'Sunucuya bağlanılamadı!');
            }
        }

        async function deleteUrun(id, ad = 'Ürün') {
            // Silme onayı modali
            const modal = `
                <div id="deleteModalOverlay" style="position: fixed; top: 0; left: 0; right: 0; bottom: 0; background: rgba(0,0,0,0.7); display: flex; align-items: center; justify-content: center; z-index: 10000;" onclick="if(event.target.id==='deleteModalOverlay') closeDeleteModal()">
                    <div style="background: white; border-radius: 15px; padding: 30px; max-width: 400px; box-shadow: 0 20px 60px rgba(0,0,0,0.3); text-align: center;" onclick="event.stopPropagation()">
                        <div style="font-size: 3em; margin-bottom: 15px;">⚠️</div>
                        <h2 style="color: #333; margin: 0 0 10px 0; font-size: 1.3em;">Ürünü Sil</h2>
                        <p style="color: #666; margin: 0 0 20px 0; font-size: 0.95em;">Bu ürünü silmek istediğinizden emin misiniz? Bu işlem geri alınamaz!</p>
                        <div style="display: flex; gap: 10px;">
                            <button onclick="confirmDeleteUrun(${id})" style="flex: 1; padding: 12px; background: #ff6b6b; color: white; border: none; border-radius: 8px; cursor: pointer; font-weight: bold; font-size: 0.95em;">🗑️ Evet, Sil</button>
                            <button onclick="closeDeleteModal()" style="flex: 1; padding: 12px; background: #667eea; color: white; border: none; border-radius: 8px; cursor: pointer; font-weight: bold; font-size: 0.95em;">✕ İptal</button>
                        </div>
                    </div>
                </div>
            `;
            document.body.insertAdjacentHTML('beforeend', modal);
        }

        function closeDeleteModal() {
            const modal = document.getElementById('deleteModalOverlay');
            if (modal) {
                modal.remove();
            }
        }

        async function confirmDeleteUrun(id) {
            try {
                const response = await fetch(API_URL + '/urunler/' + id, { method: 'DELETE' });

                closeDeleteModal();

                if (response.ok) {
                    showSuccessModal('Ürün Silindi', 'Ürün başarıyla silindi!');
                    loadStok();
                } else {
                    showErrorModal('Hata', 'Ürün silinemedi!');
                }
            } catch (error) {
                console.error('Hata:', error);
                showErrorModal('Bağlantı Hatası', 'Sunucuya bağlanılamadı!');
            }
        }
                }
            } catch (error) {
                alert('❌ Hata oluştu!');
            }
        }

        // RAPOR
        async function loadRapor() {
            const tarih = document.getElementById('raporTarihi').value || new Date().toISOString().split('T')[0];
            const tip = document.getElementById('raporTipi').value;

            try {
                const response = await fetch(API_URL + `/rapor/detay?tarih=${tarih}&tip=${tip}`);
                const data = await response.json();

                // Başlık güncelle
                document.getElementById('raporBaslik').textContent = data.tarih_baslik;

                // Gelir bilgileri
                const nakit = data.rapor.nakit_gelir || 0;
                const kart = data.rapor.kart_gelir || 0;
                const toplam_gelir = data.rapor.toplam_gelir || 0;
                const toplam_gider = data.toplam_gider || 0;
                const net_kar = data.toplam_kar || 0;

                // Özet paneli güncelle
                document.getElementById('nakit-gelir').textContent = nakit.toFixed(2) + '₺';
                document.getElementById('kart-gelir').textContent = kart.toFixed(2) + '₺';
                document.getElementById('toplam-gider').textContent = toplam_gider.toFixed(2) + '₺';
                document.getElementById('net-kar').textContent = net_kar.toFixed(2) + '₺';
                document.getElementById('siparis-sayisi').textContent = data.toplam_siparis_sayisi || 0;

                // Siparişler tablosunu oluştur
                let html = '<table style="width: 100%; border-collapse: collapse;">';
                html += '<thead style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; position: sticky; top: 0;">';
                html += '<tr><th style="padding: 12px; text-align: left; border-bottom: 2px solid #eee;"></th><th style="padding: 12px; text-align: left; border-bottom: 2px solid #eee;">Sipariş No</th><th style="padding: 12px; text-align: left; border-bottom: 2px solid #eee;">Masa</th><th style="padding: 12px; text-align: left; border-bottom: 2px solid #eee;">Tarih-Saat</th><th style="padding: 12px; text-align: left; border-bottom: 2px solid #eee;">Ürünler</th><th style="padding: 12px; text-align: right; border-bottom: 2px solid #eee;">Tutar</th><th style="padding: 12px; text-align: center; border-bottom: 2px solid #eee;">Ödeme</th></tr>';
                html += '</thead><tbody>';

                data.siparisler.forEach(siparis => {
                    const completedAt = new Date(siparis.completed_at);
                    const tarihSaat = completedAt.toLocaleString('tr-TR', { 
                        year: 'numeric',
                        month: '2-digit',
                        day: '2-digit',
                        hour: '2-digit',
                        minute: '2-digit'
                    });
                    
                    let urunlerText = siparis.urunler.map(u => `${u.ad} (${u.miktar})`).join(', ');
                    
                    const odemeRengi = siparis.odeme_yontemi === 'nakit' ? '#51cf66' : '#0dcaf0';
                    const odemeIcon = siparis.odeme_yontemi === 'nakit' ? '💵' : '💳';

                    html += `<tr style="border-bottom: 1px solid #eee;">
                        <td style="padding: 12px; text-align: center;">
                            <button class="btn btn-info" onclick="showSiparisDetails(${siparis.id})" style="padding: 4px 8px; font-size: 0.8em; margin-right: 4px;">🔍</button>
                        </td>
                        <td style="padding: 12px; font-weight: bold; color: #667eea;">${siparis.siparis_no}</td>
                        <td style="padding: 12px;">Masa ${siparis.masa_no}</td>
                        <td style="padding: 12px; font-size: 0.9em;">${tarihSaat}</td>
                        <td style="padding: 12px; font-size: 0.9em; color: #666;">${urunlerText}</td>
                        <td style="padding: 12px; text-align: right; font-weight: bold;">${siparis.toplam_tutar.toFixed(2)}₺</td>
                        <td style="padding: 12px; text-align: center; display: flex; gap: 6px; justify-content: center; align-items: center;">
                            <span style="background: ${odemeRengi}; color: white; padding: 4px 8px; border-radius: 4px; font-size: 0.85em;">
                                ${odemeIcon} ${siparis.odeme_yontemi === 'nakit' ? 'Nakit' : 'Kart'}
                            </span>
                            <button class="btn btn-danger" onclick="siparisVeritabanindenSilKontrol(${siparis.id})" style="padding: 4px 8px; font-size: 0.8em; background: #ff6b6b; color: white; border: none; border-radius: 4px; cursor: pointer;">🗑️</button>
                        </td>
                    </tr>`;
                });

                html += '</tbody></table>';

                if (data.siparisler.length === 0) {
                    html = '<p style="text-align: center; color: #999; padding: 40px;">Bu tarihte sipariş kaydı yok</p>';
                }

                document.getElementById('raporDetayContainer').innerHTML = html;
            } catch (error) {
                console.error('Hata:', error);
                document.getElementById('raporDetayContainer').innerHTML = '<p style="color: red;">Rapor yüklenemedi!</p>';
            }
        }

        async function showSiparisDetails(siparisId) {
            try {
                const response = await fetch(API_URL + `/siparisler/${siparisId}/full`);
                const siparis = await response.json();

                // Ürünleri getir (ekleme için)
                const urunResponse = await fetch(API_URL + '/urunler');
                const tumUrunler = await urunResponse.json();

                // Lokal state'de ürünleri tut (orijinal kopya yapıl)
                window.popupUrunlerOrijinal = JSON.parse(JSON.stringify(siparis.urunler));
                window.popupUrunler = JSON.parse(JSON.stringify(siparis.urunler));
                window.popupSiparisId = siparisId;
                
                let urunlerHtml = '<div style="margin: 10px 0;">';
                window.popupUrunler.forEach((u, idx) => {
                    urunlerHtml += `
                        <div style="background: #f0f0f0; padding: 10px; margin-bottom: 8px; border-radius: 8px; display: flex; justify-content: space-between; align-items: center;">
                            <div>
                                <strong>${u.ad}</strong><br>
                                <span style="font-size: 0.9em; color: #666;">${u.miktar}x ${u.birim_fiyat.toFixed(2)}₺ = ${(u.miktar * u.birim_fiyat).toFixed(2)}₺</span>
                            </div>
                            <div style="display: flex; gap: 5px; align-items: center;">
                                <button class="btn" onclick="popupUrunMiktarAzaltLokal(${idx})" style="padding: 5px 8px; background: #ff6b6b; color: white; border: none; border-radius: 4px; cursor: pointer; font-weight: bold;">−</button>
                                <span style="min-width: 25px; text-align: center; font-weight: bold;" id="urun-miktar-${idx}">${u.miktar}</span>
                                <button class="btn" onclick="popupUrunMiktarArttirLokal(${idx})" style="padding: 5px 8px; background: #51cf66; color: white; border: none; border-radius: 4px; cursor: pointer; font-weight: bold;">+</button>
                            </div>
                        </div>
                    `;
                });
                urunlerHtml += '</div>';

                // Ürün ekleme paneli
                let ekleUrunHtml = '<div style="background: #f0f0f0; padding: 10px; border-radius: 8px;"><strong style="display: block; margin-bottom: 8px;">➕ Ürün Ekle:</strong>';
                ekleUrunHtml += '<div style="display: grid; grid-template-columns: repeat(2, 1fr); gap: 5px;">';
                tumUrunler.forEach(u => {
                    ekleUrunHtml += `<button class="btn" onclick="popupUrunuEkleLokal(${u.id}, '${u.ad}', ${u.fiyat})" style="padding: 5px 8px; font-size: 0.8em; background: #667eea; color: white; border: none; border-radius: 4px; cursor: pointer;">${u.ad}<br>${u.fiyat.toFixed(2)}₺</button>`;
                });
                ekleUrunHtml += '</div></div>';

                const completed = new Date(siparis.completed_at).toLocaleString('tr-TR');
                
                // Toplam tutarı hesapla
                const toplamTutar = window.popupUrunler.reduce((sum, u) => sum + (u.miktar * u.birim_fiyat), 0);
                
                const popupContent = `
                    <div id="popupOverlay" style="position: fixed; top: 0; left: 0; right: 0; bottom: 0; background: rgba(0,0,0,0.7); display: flex; align-items: center; justify-content: center; z-index: 9999; padding: 20px;" onclick="if(event.target.id==='popupOverlay') popupIptalKontrol()">
                        <div style="background: white; border-radius: 15px; padding: 20px; max-width: 1100px; width: 98%; box-shadow: 0 20px 60px rgba(0,0,0,0.3); margin: auto; display: flex; flex-direction: column; max-height: 90vh;" onclick="event.stopPropagation()">
                            <!-- Header with Close Button -->
                            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;">
                                <h2 style="color: #667eea; margin: 0; font-size: 1.4em;">${siparis.siparis_no}</h2>
                                <button onclick="popupIptalKontrol()" style="background: #ff6b6b; color: white; border: none; border-radius: 50%; width: 32px; height: 32px; font-size: 1.2em; cursor: pointer; font-weight: bold;">×</button>
                            </div>
                            
                            <div style="background: #f8f9fa; padding: 10px; border-radius: 8px; margin-bottom: 12px; font-size: 0.9em;">
                                <p style="margin: 3px 0;"><strong>Masa:</strong> ${siparis.masa_no} | <strong>Tamamlandı:</strong> ${completed} | <strong>Ödeme:</strong> ${siparis.odeme_yontemi === 'nakit' ? '💵 Nakit' : '💳 Kart'}</p>
                            </div>

                            <!-- Sol/Sağ Grid - Scrollable Content -->
                            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-bottom: 12px; flex: 1; min-height: 0;">
                                <!-- SOL: Mevcut Ürünler -->
                                <div style="display: flex; flex-direction: column; min-height: 0;">
                                    <h4 style="color: #333; margin: 0 0 8px 0; font-size: 0.95em;">📦 Mevcut Ürünler</h4>
                                    <div id="popupUrunlerContainer" style="background: #f9f9f9; padding: 10px; border-radius: 8px; flex: 1; overflow-y: auto;">
                                        ${urunlerHtml}
                                    </div>
                                </div>

                                <!-- SAĞ: Ürün Ekle -->
                                <div style="display: flex; flex-direction: column; min-height: 0;">
                                    <h4 style="color: #333; margin: 0 0 8px 0; font-size: 0.95em;">➕ Ürün Ekle</h4>
                                    <div id="popupEkleContainer" style="background: #f9f9f9; padding: 10px; border-radius: 8px; flex: 1; overflow-y: auto;">
                                        ${ekleUrunHtml}
                                    </div>
                                </div>
                            </div>

                            <!-- Toplam Tutar -->
                            <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 12px; border-radius: 8px; margin-bottom: 12px; text-align: center;">
                                <p style="margin: 0 0 3px 0; font-size: 0.85em;">Toplam Tutar</p>
                                <p style="margin: 0; font-size: 1.6em; font-weight: bold;" id="popupToplamTutar">${toplamTutar.toFixed(2)}₺</p>
                            </div>

                            <!-- Kaydet Butonu (Her zaman görünsün) -->
                            <button class="btn btn-success" onclick="popupKaydet()" style="width: 100%; padding: 12px; font-size: 1em; background: #51cf66; color: white; border: none; border-radius: 8px; cursor: pointer; font-weight: bold;">💾 Kaydet</button>
                        </div>
                    </div>
                `;

                document.body.insertAdjacentHTML('beforeend', popupContent);
            } catch (error) {
                alert('Detaylar yüklenemedi!');
                console.error(error);
            }
        }

        function popupDegisiklikVarMi() {
            // Orijinal ve mevcut state'i karşılaştır
            if (window.popupUrunlerOrijinal.length !== window.popupUrunler.length) {
                return true;
            }
            
            for (let i = 0; i < window.popupUrunler.length; i++) {
                const orijinal = window.popupUrunlerOrijinal.find(u => u.urun_id === window.popupUrunler[i].urun_id);
                if (!orijinal || orijinal.miktar !== window.popupUrunler[i].miktar) {
                    return true;
                }
            }
            
            return false;
        }

        function popupIptalKontrol() {
            if (popupDegisiklikVarMi()) {
                if (confirm('Değişiklikleri kaydetmek istediğinizden emin misiniz? Kaydetmezseniz değişiklikler kaybolacak!')) {
                    popupKaydet();
                } else {
                    closePopup();
                }
            } else {
                closePopup();
            }
        }

        function popupUrunuEkleLokal(urunId, urunAd, fiyat) {
            // Lokal state'e ürün ekle
            const mevcutUrun = window.popupUrunler.find(u => u.urun_id === urunId);
            if (mevcutUrun) {
                mevcutUrun.miktar++;
            } else {
                window.popupUrunler.push({
                    urun_id: urunId,
                    ad: urunAd,
                    miktar: 1,
                    birim_fiyat: fiyat
                });
            }
            popupGuncelle();
        }

        function popupUrunMiktarArttirLokal(idx) {
            window.popupUrunler[idx].miktar++;
            popupGuncelle();
        }

        function popupUrunMiktarAzaltLokal(idx) {
            if (window.popupUrunler[idx].miktar <= 1) {
                window.popupUrunler.splice(idx, 1);
            } else {
                window.popupUrunler[idx].miktar--;
            }
            popupGuncelle();
        }

        function popupGuncelle() {
            // Ürünler listesini güncelle
            let html = '<div style="margin: 10px 0;">';
            window.popupUrunler.forEach((u, idx) => {
                html += `
                    <div style="background: #f0f0f0; padding: 10px; margin-bottom: 8px; border-radius: 8px; display: flex; justify-content: space-between; align-items: center;">
                        <div>
                            <strong>${u.ad}</strong><br>
                            <span style="font-size: 0.9em; color: #666;">${u.miktar}x ${u.birim_fiyat.toFixed(2)}₺ = ${(u.miktar * u.birim_fiyat).toFixed(2)}₺</span>
                        </div>
                        <div style="display: flex; gap: 5px; align-items: center;">
                            <button class="btn" onclick="popupUrunMiktarAzaltLokal(${idx})" style="padding: 5px 8px; background: #ff6b6b; color: white; border: none; border-radius: 4px; cursor: pointer; font-weight: bold;">−</button>
                            <span style="min-width: 25px; text-align: center; font-weight: bold;">${u.miktar}</span>
                            <button class="btn" onclick="popupUrunMiktarArttirLokal(${idx})" style="padding: 5px 8px; background: #51cf66; color: white; border: none; border-radius: 4px; cursor: pointer; font-weight: bold;">+</button>
                        </div>
                    </div>
                `;
            });
            html += '</div>';
            
            document.getElementById('popupUrunlerContainer').innerHTML = html;
            
            // Toplam tutarı güncelle
            const toplamTutar = window.popupUrunler.reduce((sum, u) => sum + (u.miktar * u.birim_fiyat), 0);
            document.getElementById('popupToplamTutar').textContent = toplamTutar.toFixed(2) + '₺';
        }

        async function popupKaydet() {
            // Backend'e değişiklikleri gönder
            try {
                const siparisId = window.popupSiparisId;
                
                // Önce eski ürünleri al
                const response = await fetch(API_URL + `/siparisler/${siparisId}/full`);
                const eski = await response.json();
                
                // Silinen ürünleri sil
                for (const u of eski.urunler) {
                    if (!window.popupUrunler.find(p => p.urun_id === u.urun_id)) {
                        await fetch(API_URL + `/siparisler/${siparisId}/urun/${u.urun_id}`, {
                            method: 'DELETE'
                        });
                    }
                }
                
                // Miktar değişenleri güncelle
                for (const u of window.popupUrunler) {
                    const eski_u = eski.urunler.find(e => e.urun_id === u.urun_id);
                    if (eski_u && eski_u.miktar !== u.miktar) {
                        const fark = u.miktar - eski_u.miktar;
                        if (fark > 0) {
                            // Ekle
                            for (let i = 0; i < fark; i++) {
                                await fetch(API_URL + `/siparisler/${siparisId}/urun`, {
                                    method: 'POST',
                                    headers: { 'Content-Type': 'application/json' },
                                    body: JSON.stringify({ urun_id: u.urun_id })
                                });
                            }
                        } else {
                            // Azalt
                            for (let i = 0; i < Math.abs(fark); i++) {
                                await fetch(API_URL + `/siparisler/${siparisId}/urun/${u.urun_id}/azalt`, {
                                    method: 'PUT'
                                });
                            }
                        }
                    } else if (!eski_u) {
                        // Yeni ürün ekle
                        await fetch(API_URL + `/siparisler/${siparisId}/urun`, {
                            method: 'POST',
                            headers: { 'Content-Type': 'application/json' },
                            body: JSON.stringify({ urun_id: u.urun_id })
                        });
                    }
                }
                
                alert('✅ Değişiklikler kaydedildi!');
                
                // State'i reset et
                window.popupUrunler = null;
                window.popupUrunlerOrijinal = null;
                window.popupSiparisId = null;
                
                closePopup();
                loadRapor();
            } catch (error) {
                console.error('Hata:', error);
                alert('❌ Kaydetme başarısız!');
            }
        }

        function closePopup() {
            // Popup div'ini ID'sinden sil
            const popupOverlay = document.getElementById('popupOverlay');
            if (popupOverlay) {
                popupOverlay.remove();
            }
        }

        async function urunuSiparistenCikar(siparisId, urunId) {
            if (!confirm('Bu ürünü siparişten çıkartmak istediğinizden emin misiniz?')) return;

            try {
                const response = await fetch(API_URL + `/siparisler/${siparisId}/urun/${urunId}`, {
                    method: 'DELETE'
                });

                if (response.ok) {
                    alert('✅ Ürün çıkarıldı!');
                    // Popup'ı kapat ve raporu yenile
                    closePopup();
                    loadRapor();
                } else {
                    alert('❌ Hata oluştu!');
                }
            } catch (error) {
                console.error('Hata:', error);
                alert('❌ Bağlantı hatası!');
            }
        }

        async function urunuSipariseBagla(siparisId, urunId, urunAd, fiyat) {
            const miktar = prompt(`${urunAd} kaç adet eklemek istiyorsunuz?`, '1');
            if (miktar === null || parseInt(miktar) <= 0) return;

            try {
                // Ürünü 'miktar' kadar ekle
                for (let i = 0; i < parseInt(miktar); i++) {
                    await fetch(API_URL + `/siparisler/${siparisId}/urun`, {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ urun_id: urunId })
                    });
                }

                alert('✅ Ürün eklendi!');
                // Popup'ı kapat ve raporu yenile
                closePopup();
                loadRapor();
            } catch (error) {
                console.error('Hata:', error);
                alert('❌ Bağlantı hatası!');
            }
        }


        function siparisVeritabanindenSilKontrol(siparisId) {
            const modalContent = `
                <div id="silmeModalOverlay" style="position: fixed; top: 0; left: 0; right: 0; bottom: 0; background: rgba(0,0,0,0.7); display: flex; align-items: center; justify-content: center; z-index: 10000;" onclick="if(event.target.id==='silmeModalOverlay') closeSilmeModal()">
                    <div style="background: white; border-radius: 15px; padding: 30px; max-width: 400px; box-shadow: 0 20px 60px rgba(0,0,0,0.3); text-align: center;" onclick="event.stopPropagation()">
                        <div style="font-size: 3em; margin-bottom: 15px;">⚠️</div>
                        <h2 style="color: #333; margin: 0 0 10px 0; font-size: 1.3em;">Siparişi Sil</h2>
                        <p style="color: #666; margin: 0 0 20px 0; font-size: 0.95em;">Bu siparişi tamamen silmek istediğinizden emin misiniz? Bu işlem geri alınamaz!</p>
                        
                        <div style="display: flex; gap: 10px;">
                            <button onclick="siparisVeritabanindenSil(${siparisId})" style="flex: 1; padding: 12px; background: #ff6b6b; color: white; border: none; border-radius: 8px; cursor: pointer; font-weight: bold; font-size: 0.95em;">🗑️ Evet, Sil</button>
                            <button onclick="closeSilmeModal()" style="flex: 1; padding: 12px; background: #667eea; color: white; border: none; border-radius: 8px; cursor: pointer; font-weight: bold; font-size: 0.95em;">✕ İptal</button>
                        </div>
                    </div>
                </div>
            `;
            
            document.body.insertAdjacentHTML('beforeend', modalContent);
        }

        function closeSilmeModal() {
            const modal = document.getElementById('silmeModalOverlay');
            if (modal) {
                modal.remove();
            }
        }

        async function siparisVeritabanindenSil(siparisId) {
            try {
                const response = await fetch(API_URL + `/siparisler/${siparisId}`, {
                    method: 'DELETE'
                });

                closeSilmeModal();

                if (response.ok) {
                    alert('✅ Sipariş silindi!');
                    loadRapor();
                } else {
                    alert('❌ Hata oluştu!');
                }
            } catch (error) {
                console.error('Hata:', error);
                alert('❌ Bağlantı hatası!');
            }
        }

        function oncekiGun() {
            const tarih = document.getElementById('raporTarihi').value || new Date().toISOString().split('T')[0];
            const date = new Date(tarih);
            date.setDate(date.getDate() - 1);
            document.getElementById('raporTarihi').value = date.toISOString().split('T')[0];
            loadRapor();
        }

        function sonrakiGun() {
            const tarih = document.getElementById('raporTarihi').value || new Date().toISOString().split('T')[0];
            const date = new Date(tarih);
            date.setDate(date.getDate() + 1);
            document.getElementById('raporTarihi').value = date.toISOString().split('T')[0];
            loadRapor();
        }

        // GİDER YÖNETİMİ
        async function loadGiderler() {
            const today = new Date().toISOString().split('T')[0];
            document.getElementById('giderTarihi').value = today;
            
            try {
                const response = await fetch(API_URL + `/giderler?tarih=${today}`);
                const giderler = await response.json();

                let html = '<table style="width: 100%; border-collapse: collapse;">';
                html += '<thead style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white;">';
                html += '<tr><th style="padding: 12px; text-align: left; border-bottom: 2px solid #eee;">Tarih</th><th style="padding: 12px; text-align: left; border-bottom: 2px solid #eee;">Açıklama</th><th style="padding: 12px; text-align: left; border-bottom: 2px solid #eee;">Kategori</th><th style="padding: 12px; text-align: right; border-bottom: 2px solid #eee;">Tutar</th><th style="padding: 12px; text-align: center; border-bottom: 2px solid #eee;">İşlem</th></tr>';
                html += '</thead><tbody>';

                let toplam_gider = 0;
                giderler.forEach(g => {
                    toplam_gider += g.tutar;
                    html += `<tr style="border-bottom: 1px solid #eee;">
                        <td style="padding: 12px;">${g.tarih}</td>
                        <td style="padding: 12px;">${g.aciklama}</td>
                        <td style="padding: 12px;"><span style="background: #e3f2fd; padding: 4px 8px; border-radius: 4px; font-size: 0.85em;">${g.kategori}</span></td>
                        <td style="padding: 12px; text-align: right; font-weight: bold; color: #ff6b6b;">${g.tutar.toFixed(2)}₺</td>
                        <td style="padding: 12px; text-align: center;">
                            <button class="btn btn-danger" onclick="deleteGider(${g.id})" style="padding: 4px 8px;">🗑️</button>
                        </td>
                    </tr>`;
                });

                html += '</tbody></table>';

                if (giderler.length === 0) {
                    html = '<p style="text-align: center; color: #999; padding: 40px;">Bu tarihte gider kaydı yok</p>';
                }

                document.getElementById('giderListesi').innerHTML = html;
            } catch (error) {
                console.error('Hata:', error);
                document.getElementById('giderListesi').innerHTML = '<p style="color: red;">Giderler yüklenemedi!</p>';
            }
        }

        async function yeniGiderEkle() {
            const tarih = document.getElementById('giderTarihi').value;
            const aciklama = document.getElementById('giderAciklama').value.trim();
            const kategori = document.getElementById('giderKategori').value;
            const tutar = parseFloat(document.getElementById('giderTutar').value);

            if (!tarih || !aciklama || !tutar || tutar <= 0) {
                alert('Lütfen tüm alanları doldurun!');
                return;
            }

            try {
                const response = await fetch(API_URL + '/giderler', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ tarih, aciklama, kategori, tutar })
                });

                if (response.ok) {
                    alert('✅ Gider eklendi!');
                    document.getElementById('giderAciklama').value = '';
                    document.getElementById('giderTutar').value = '';
                    loadGiderler();
                } else {
                    alert('❌ Hata oluştu!');
                }
            } catch (error) {
                console.error('Hata:', error);
                alert('❌ Bağlantı hatası!');
            }
        }

        async function deleteGider(giderId) {
            if (!confirm('Bu gideri silmek istediğinizden emin misiniz?')) return;

            try {
                const response = await fetch(API_URL + `/giderler/${giderId}`, {
                    method: 'DELETE'
                });

                if (response.ok) {
                    alert('✅ Gider silindi!');
                    loadGiderler();
                } else {
                    alert('❌ Hata oluştu!');
                }
            } catch (error) {
                console.error('Hata:', error);
                alert('❌ Bağlantı hatası!');
            }
        }

        // MASALAR
        async function loadMasalar() {
            try {
                const response = await fetch(API_URL + '/masalar');
                const masalar = await response.json();

                let html = '';

                masalar.forEach(masa => {
                    const bgClass = masa.durum === 'empty' ? 'empty' : 'occupied';
                    const status = masa.durum === 'occupied' ? 'DOLU' : 'BOŞ';

                    html += `<div class="masa-card ${bgClass}" onclick="girisYap(${masa.id}, ${masa.masa_no})">
                        <div class="masa-no">MASA ${masa.masa_no}</div>
                        <div class="masa-status">${status}</div>
                        <div class="masa-total">${(masa.toplam || 0).toFixed(2)}₺</div>
                    </div>`;
                });

                document.getElementById('masaGrid').innerHTML = html;
            } catch (error) {
                console.error('Hata:', error);
                document.getElementById('masaGrid').innerHTML = '<p style="color: red;">Masalar yüklenemedi!</p>';
            }
        }

        // SİPARİŞ YÖNETİMİ
        async function girisYap(masa, masaNo) {
            masaId = masa;
            
            // Tarih-saat bilgisini göster
            const now = new Date();
            const tarihSaat = now.toLocaleString('tr-TR', { 
                year: 'numeric',
                month: '2-digit',
                day: '2-digit',
                hour: '2-digit',
                minute: '2-digit'
            });
            
            document.getElementById('masaBaslik').textContent = `🍽️ Masa ${masaNo}`;
            document.getElementById('masaTarihSaat').textContent = `📅 ${tarihSaat}`;

            try {
                // Masa notu yükle
                const masaResponse = await fetch(API_URL + '/masalar/' + masa);
                const masaData = await masaResponse.json();
                document.getElementById('masaNotu').value = masaData.masa_notu || '';

                // Sipariş oluştur/aç
                const siparisResponse = await fetch(API_URL + '/siparisler', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ masa_id: masa })
                });

                const siparisData = await siparisResponse.json();
                siparisId = siparisData.siparis_id;

                goToPage('siparis');
            } catch (error) {
                console.error('Hata:', error);
                alert('❌ Masa açılamadı!');
            }
        }

        async function loadSiparis() {
            try {
                // Ürünleri global variable'a kaydet
                const urunResponse = await fetch(API_URL + '/urunler');
                window.tumUrunler = await urunResponse.json();

                // İlk kez butonları yükle
                await loadUrunButonlari();

                // Sipariş detaylarını yükle
                await refreshSiparis();
            } catch (error) {
                console.error('Hata:', error);
            }
        }

        async function loadUrunButonlari() {
            const kategori = document.getElementById('kategoriFilter').value;
            
            // Kategori filtresi uygula
            let filtrelenmisUrunler = window.tumUrunler;
            if (kategori) {
                filtrelenmisUrunler = window.tumUrunler.filter(u => u.kategori === kategori);
            }

            let urunHTML = '';
            filtrelenmisUrunler.forEach(u => {
                urunHTML += `<button class="btn-urun" onclick="urunEkle(${u.id}, '${u.ad}', ${u.fiyat})">${u.ad}<br><strong>${u.fiyat.toFixed(2)}₺</strong></button>`;
            });

            if (urunHTML === '') {
                urunHTML = '<p style="grid-column: 1/-1; text-align: center; color: #999;">Bu kategoride ürün yok</p>';
            }

            document.getElementById('urunButtons').innerHTML = urunHTML;
        }

        async function urunEkle(urunId, ad, fiyat) {
            try {
                const response = await fetch(API_URL + '/siparisler/' + siparisId + '/urun', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ urun_id: urunId })
                });

                if (response.ok) {
                    await refreshSiparis();
                }
            } catch (error) {
                alert('❌ Ürün eklenemedi!');
            }
        }

        async function refreshSiparis() {
            try {
                const response = await fetch(API_URL + '/siparisler/' + siparisId);
                const data = await response.json();

                // Sipariş listesi
                let siparisHTML = '';

                if (data.urunler && data.urunler.length > 0) {
                    data.urunler.forEach(u => {
                        const toplam = (u.miktar * u.birim_fiyat).toFixed(2);
                        siparisHTML += `<div class="siparis-item">
                            <div class="siparis-item-info">
                                <div class="siparis-item-ad">${u.ad}</div>
                                <div class="siparis-item-detay">${u.birim_fiyat.toFixed(2)}₺ = ${toplam}₺</div>
                            </div>
                            <div class="siparis-item-controls">
                                <button class="btn-qty btn-qty-minus" onclick="miktarAzalt(${u.urun_id})">−</button>
                                <div class="qty-display">${u.miktar}</div>
                                <button class="btn-qty" onclick="miktarArttir(${u.urun_id})">+</button>
                            </div>
                        </div>`;
                    });
                } else {
                    siparisHTML = '<p style="text-align: center; color: #ccc;">Sipariş boş</p>';
                }

                document.getElementById('siparisList').innerHTML = siparisHTML;

                // Toplam tutar
                const toplam = data.siparis.toplam_tutar || 0;
                document.getElementById('toplamTutar').textContent = toplam.toFixed(2) + '₺';
                document.getElementById('odenmisTutar').value = toplam.toFixed(2);
            } catch (error) {
                console.error('Hata:', error);
            }
        }

        async function miktarArttir(urunId) {
            try {
                const response = await fetch(API_URL + '/siparisler/' + siparisId + '/urun', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ urun_id: urunId })
                });

                if (response.ok) {
                    await refreshSiparis();
                }
            } catch (error) {
                alert('❌ Hata oluştu!');
            }
        }

        async function miktarAzalt(urunId) {
            try {
                const response = await fetch(API_URL + '/siparisler/' + siparisId + '/urun/' + urunId + '/azalt', {
                    method: 'PUT',
                    headers: { 'Content-Type': 'application/json' }
                });

                if (response.ok) {
                    await refreshSiparis();
                }
            } catch (error) {
                alert('❌ Hata oluştu!');
            }
        }

        async function masaNotuKaydet() {
            const notu = document.getElementById('masaNotu').value;

            try {
                const response = await fetch(API_URL + '/masalar/' + masaId + '/notu', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ notu })
                });

                if (response.ok) {
                    alert('✅ Not kaydedildi!');
                }
            } catch (error) {
                alert('❌ Not kaydedilemedi!');
            }
        }

        async function odemeYap() {
            const odemeYontemi = document.getElementById('odemeYontemi').value;
            const odenmisTutar = parseFloat(document.getElementById('odenmisTutar').value);
            const toplamTutar = parseFloat(document.getElementById('toplamTutar').textContent);

            // 0₺ bile olsa kapatabiliriz
            if (isNaN(odenmisTutar) || odenmisTutar < 0) {
                alert('❌ Lütfen geçerli bir tutar girin!');
                return;
            }

            // 0₺ ise onay iste
            if (toplamTutar === 0) {
                if (!confirm('Bu masayı 0₺ ile kapatmak istediğinizden emin misiniz? (Sipariş kaydedilmeyecek)')) {
                    return;
                }
            }

            try {
                const response = await fetch(API_URL + '/siparisler/' + siparisId + '/odeme', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        odeme_yontemi: odemeYontemi,
                        odenen_tutar: odenmisTutar,
                        bos_masa: toplamTutar === 0  // 0₺ ise boş masa işareti
                    })
                });

                const data = await response.json();

                if (response.ok) {
                    const paraUstu = data.para_ustu.toFixed(2);
                    
                    if (toplamTutar === 0) {
                        alert(`✅ Masa kapatıldı!\\n\\nSipariş tutarı: 0.00₺`);
                    } else {
                        alert(`✅ Ödeme alındı!\\n\\nTutar: ${toplamTutar.toFixed(2)}₺\\nÖdenen: ${odenmisTutar.toFixed(2)}₺\\nPara Üstü: ${paraUstu}₺`);
                    }
                    
                    goToPage('masalar');
                } else {
                    alert(`❌ Hata: ${data.error || 'İşlem başarısız!'}`);
                    console.error('Hata:', data);
                }
            } catch (error) {
                console.error('Bağlantı hatası:', error);
                alert(`❌ Bağlantı hatası: ${error.message}`);
            }
        }
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_CONTENT)

if __name__ == '__main__':
    init_db()
    print("✅ Dönerci Sistemi başlatılıyor...")
    print("📍 http://localhost:5001 adresine gidin")
    print("💾 Veritabanı: donerci.db")
    # Cache problemini çözmek için debug=False ve cache control headers ekle
    @app.after_request
    def set_cache_headers(response):
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
        return response
    
    app.run(debug=False, host='0.0.0.0', port=5001)
