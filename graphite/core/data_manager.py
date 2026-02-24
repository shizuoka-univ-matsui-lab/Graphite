import pandas as pd
import os


class DataManager:
    def __init__(self):
        # 読み込んだデータを保持する辞書 {ファイル名: DataFrame}
        self.datasets = {}
        # オリジナルのファイルパスを保持 {ファイル名: full_path}
        self.paths = {}

    def load_csv(self, file_path):
        """
        CSVを読み込み、ヘッダーを自動検知してスキップします。
        """
        filename = os.path.basename(file_path)

        # ヘッダー（TIMEなどの列名）が始まる行を探す
        skip_rows = 0
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                for i, line in enumerate(f):
                    # オシロデータ特有のキーワード 'TIME' を探す
                    if 'TIME' in line.upper():
                        skip_rows = i
                        break

            # データの読み込み
            df = pd.read_csv(file_path, skiprows=skip_rows)
            self.datasets[filename] = df
            self.paths[filename] = file_path
            return filename, df

        except Exception as e:
            raise Exception(f"ファイルの読み込みに失敗しました: {e}")

    def get_dataset(self, filename):
        """保持しているDataFrameを取得"""
        return self.datasets.get(filename)

    def get_all_filenames(self):
        """読み込み済みファイル名の一覧を取得"""
        return list(self.datasets.keys())

    def get_columns(self, filename):
        """特定のファイルの列名リストを取得"""
        df = self.get_dataset(filename)
        return list(df.columns) if df is not None else []
