CREATE TABLE IF NOT EXISTS events (page TEXT NOT NULL, visitor TEXT NOT NULL, kind TEXT NOT NULL CHECK(kind IN ('view','like')), PRIMARY KEY(page,visitor,kind));
