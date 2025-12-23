#### 1. Архитектура высокого уровня

- **Backend**: Django 5.x 
- **БД**: PostgreSQL (модели для видео и эпизодов).
- **Асинхронная обработка**: Celery 5.x + Redis (брокер) 
- **CV-пайплайн**: Клонированный репозиторий как submodule или копия в проекте (папка volleyball_tracking/).
- **Хранение файлов**: Локально в media/videos/<user_id>/ и media/processed/<video_id>/ (с поддиректориями для csv, tracks, reels).
- **Frontend**: Django templates + Bootstrap + HTML5 video player (с поддержкой диапазонов для эпизодов).
- **Deployment**: Docker Compose (django + postgres + redis + celery worker).



Диаграмма представлена в синтаксисе Mermaid (sequenceDiagram). Вы можете скопировать код и вставить в любой рендерер Mermaid (например, mermaid.live, VS Code с плагином, Notion, Obsidian и т.д.).



```mermaid

sequenceDiagram
    participant U as Пользователь (Browser)
    participant V as Django Views
    participant M as Модели БД (PostgreSQL)
    participant C as Celery Worker
    participant FS as Файловая система
    participant VT as Volleyball Tracking (скрипты)

    U->>V: POST /upload/ (видео файл + optional fps)
    V->>M: Создаёт VideoUpload (status='uploaded')
    V->>C: Запускает chain: run_detection → run_tracking (video_id)
    V-->>U: Редирект на страницу видео (статус "Обработка...")

    Note over C,VT: Фоновая обработка

    C->>VT: uv run inference_onnx_seq9_gray_v2.py (--only_csv)
    VT->>FS: Создаёт processed/<id>/.../ball.csv
    C->>M: Обновляет status='tracking'

    C->>VT: uv run track_calculator.py
    VT->>FS: Создаёт tracks/track_XXXX.json

    loop Для каждого track_XXXX.json
        C->>VT: uv run make_reels.py
        VT->>FS: Создаёт reels/reel_XXXX.mp4 + thumbnails
        C->>M: Создаёт Episode (start/end_frame, reel_video, thumbnail)
    end

    C->>M: Обновляет VideoUpload status='ready'

    Note over U,V: Пользователь обновляет страницу (polling или вручную)

    U->>V: GET /video/<id>/
    V->>M: Получает VideoUpload + episodes
    V-->>U: HTML-страница со списком эпизодов

    alt Просмотр эпизода (оригинал)
        U->>V: Клик "Просмотреть эпизод"
        V-->>U: <video src=original_video.url #t=start,end>
        U->>FS: Стриминг оригинального видео (range requests)
    end

    alt Просмотр/скачивание Reel
        U->>V: Клик "Reel"
        V-->>U: <video src=episode.reel_video.url> или download link
        U->>FS: Стриминг/скачивание reel.mp4 (9:16)
    end
```

### Краткое описание ключевых взаимодействий

1. **Загрузка и запуск обработки** — синхронно создаётся запись в БД, сразу запускается Celery-chain.
2. **Фоновая обработка** — полностью в Celery Worker:
    - Детекция мяча → CSV.
    - Расчёт траекторий → JSON-треки.
    - Для каждого трека автоматически генерируется reel и сохраняется Episode в БД.


#### 1. Component Diagram (Архитектура компонентов)



```mermaid
graph TD
    subgraph Browser[Клиент]
        A[HTML Templates + Bootstrap]
        B[HTML5 Video Player]
    end

    subgraph Django_App[Django Application]
        C[Django Views & Forms]
        D[Django Models VideoUpload, Episode]
        E[Celery Tasks detection, tracking, reels]
        F[volleyball_tracking submodule inference_onnx_..., track_calculator.py, make_reels.py]
    end

    subgraph Background[Django Application]
        G[Celery Beat опционально]
        H[Celery Worker несколько экземпляров]
    end

    subgraph Infrastructure[Инфраструктура]
        I[PostgreSQL]
        J[Redis брокер и backend]
        K[Файловая система MEDIA_ROOT<br>videos/, processed/, reels/, thumbnails/]
    end

    A -->|HTTP запросы| C
    C -->|Чтение/запись| D
    D -->|ORM| I
    C -->|Запуск chain| E
    E -->|Очереди задач| H
    H -->|Выполнение| F
    F -->|subprocess + OpenCV/ONNX| K
    H -->|Результаты в БД| D
    C -->|Статика и media| K
    H -->|Брокер| J
    B -->|Стрим видео| K
    
```


#### 2. Class Diagram (Связи моделей)



```mermaid
classDiagram
    direction TB

    class User {
        +Integer id
        +CharField username
        +EmailField email
        +... (django.contrib.auth.User)
    }

    class VideoUpload {
        +BigInteger id
        +ForeignKey user
        +FileField original_video
        +DateTimeField uploaded_at
        +PositiveIntegerField fps
        +CharField status
        +__str__()
        +get_processed_dir()
    }

    class Episode {
        +BigInteger id
        +ForeignKey video
        +CharField track_id
        +PositiveIntegerField start_frame
        +PositiveIntegerField end_frame
        +FileField reel_video (nullable)
        +ImageField thumbnail (nullable)
        +DateTimeField created_at
        +duration_seconds() property
        +start_time() property
        +end_time() property
        +__str__()
    }

    User "1" --> "many" VideoUpload : владеет
    VideoUpload "1" --> "many" Episode : содержит
```

**Пояснение**: Классическая UML-диаграмма классов. Показывает композицию (VideoUpload содержит множество Episode) и связь с встроенной моделью User. Свойства и методы выделены для ясности.