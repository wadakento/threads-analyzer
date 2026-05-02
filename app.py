import os
import pandas as pd
import streamlit as st
from apify_client import ApifyClient
from dotenv import load_dotenv

# --- 事前準備 ---
# .envファイルから環境変数を読み込む
load_dotenv()
APIFY_API_TOKEN = os.getenv("APIFY_API_TOKEN")

# 1. アプリのタイトル
st.title("Threads 投稿分析ツール 📱")

# 2. 使い方などの簡単な説明
st.write("指定したアカウントから、設定した「いいね数」以上のバズった投稿を抽出します。")

# 3. ユーザー名を入力するボックス
# （画面で入力された文字が target_username という変数に入ります）
target_username = st.text_input("Threadsのユーザー名（@マークなし）", value="junken_panda")

# 4. いいね数の閾値を設定するスライダー
# （スライダーで選んだ数字が like_threshold という変数に入ります）
like_threshold = st.slider("バズの基準（いいね数）", min_value=1, max_value=200, value=5)

# 5. 取得する最大投稿数を設定するスライダー
# （APIの無料枠を消費しすぎないよう、MAXは200件程度に制限しておくと安全です）
max_posts = st.slider("最大取得件数", min_value=10, max_value=200, value=50, step=10)

# Actor IDは固定しておきます
ACTOR_ID = "futurizerush/meta-threads-scraper"

# 5. 分析開始ボタン
if st.button("🚀 分析を開始する"):
    
    if not APIFY_API_TOKEN:
        st.error("エラー: APIトークンが設定されていません。.envファイルを確認してください。")
    elif not target_username:
        st.warning("ユーザー名を入力してください。")
    else:
        # ★ポイント1：処理中であることを伝える「くるくる（スピナー）」を表示
        with st.spinner(f"「{target_username}」さんの投稿を取得・分析しています。数分かかる場合があります..."):
            
            try:
                # ここからは analyze_threads.py と同じ Apify の処理です
                client = ApifyClient(APIFY_API_TOKEN)
                
                # 画面で入力された値（target_username など）をセット
                run_input = {
                    "mode": "user",
                    "usernames": [target_username],
                    "max_posts": max_posts,
                    "search_filter": "top"
                }
                
                run = client.actor(ACTOR_ID).call(run_input=run_input)
                dataset_id = run["defaultDatasetId"]
                items = client.dataset(dataset_id).list_items().items
                
                if not items:
                    st.warning("取得できた投稿がありませんでした。対象ユーザーが存在しないか、投稿がない可能性があります。")
                else:
                    viral_posts = []
                    for item in items:
                        like_count = item.get("like_count", 0)
                        # 画面のスライダーで設定した値（like_threshold）と比較
                        if like_count >= like_threshold:
                            viral_posts.append({
                                "いいね数": like_count,
                                "投稿URL": item.get("post_url", "URLなし"),
                                "投稿テキスト": item.get("text_content", "テキストなし"),
                            })
                    
                    if viral_posts:
                        # ★ポイント2：print() の代わりに st.success() で成功メッセージを表示
                        st.success(f"✨ バズった投稿が {len(viral_posts)} 件見つかりました！")
                        
                        # ★ポイント3：データをPandasを使って表（データフレーム）に変換し、画面に表示
                        df = pd.DataFrame(viral_posts)
                        st.dataframe(df)
                        
                        # ★ポイント4：勝手に保存せず「ダウンロードボタン」を作る
                        csv_data = df.to_csv(index=False, encoding="utf-8-sig")
                        st.download_button(
                            label="📥 CSVファイルをダウンロード",
                            data=csv_data,
                            file_name=f"viral_posts_{target_username}.csv",
                            mime="text/csv"
                        )
                    else:
                        st.info(f"いいね数が {like_threshold} 以上の投稿は見つかりませんでした。")
                        
            except Exception as e:
                # ★ポイント5：エラーも画面上に赤色で表示させる
                st.error(f"エラーが発生しました: {e}")
