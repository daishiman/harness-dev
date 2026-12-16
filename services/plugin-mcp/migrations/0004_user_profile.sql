-- 利用者の名前と所属 (管理者が入れる)。権限を付けてよいかを、メールアドレスだけでなく「誰で、どこの人か」で判断するため。
--
-- 扱う個人情報の範囲は docs/personal-data.md が正本。ここに足すのはその 2 項目だけで、電話番号・住所・社員番号などは持たない。
-- 既にある行は NULL のまま残す (画面は「未登録」と出し、直す操作を出す)。新しく足す人は API が両方を必須にする。
-- 監査ログには名前も所属も書かない (audit_log は内部 ID だけを持つ決まりのまま)。
ALTER TABLE users ADD COLUMN name TEXT CHECK (name IS NULL OR length(name) BETWEEN 1 AND 60);
ALTER TABLE users ADD COLUMN org TEXT CHECK (org IS NULL OR length(org) BETWEEN 1 AND 80);
