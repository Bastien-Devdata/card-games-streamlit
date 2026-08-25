import os
import streamlit as st

def inject_theme():
    css_path = os.path.join(os.path.dirname(__file__), "theme.css")
    with open(css_path, "r", encoding="utf-8") as f:
        css = f.read()
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)

def game_header(title: str):
    st.markdown(f"<div class='game-header'>🃏 {title}</div>", unsafe_allow_html=True)

def stats_box(game: str, wins: int, losses: int, pushes: int = 0):
    rate = (wins / max(1, wins+losses+pushes)) * 100
    st.markdown(
        f"""
        <div class='stats-box'>
          <div class='stats-title'>{game}</div>
          <div class='stats-grid'>
            <div><b>Victoires</b><br>{wins}</div>
            <div><b>Défaites</b><br>{losses}</div>
            <div><b>Égalités</b><br>{pushes}</div>
            <div><b>Taux</b><br>{rate:.0f}%</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True
    )
