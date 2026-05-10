import os
from datetime import datetime
from flask import (
    Flask, render_template, request, redirect, url_for,
    session, jsonify, flash
)
from models import db, Category, User, Document, Comment, Collection
from seed_data import seed_database


def create_app():
    app = Flask(__name__)
    base_dir = os.path.abspath(os.path.dirname(__file__))
    db_path = os.path.join(base_dir, 'data', 'wenku.db')
    app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SECRET_KEY'] = 'wenku-baidu-mock-secret-key-2024'
    db.init_app(app)
    return app


app = create_app()

# ── Helpers ──────────────────────────────────────────────────────

FORMAT_COLORS = {
    'doc': '#2b79e2',
    'pdf': '#e84c3d',
    'ppt': '#f39c12',
    'xls': '#27ae60',
    'txt': '#95a5a6',
}

PER_PAGE = 20


def get_current_user():
    uid = session.get('user_id')
    if uid:
        return User.query.get(uid)
    return None


def get_top_categories():
    return Category.query.filter_by(parent_id=None).order_by(Category.sort_order).all()


def render_stars(rating):
    full = int(rating)
    half = 1 if rating - full >= 0.5 else 0
    empty = 5 - full - half
    return '★' * full + ('★' if half else '') + '☆' * max(0, 5 - full - half)


@app.context_processor
def inject_globals():
    return {
        'current_user': get_current_user(),
        'top_categories': get_top_categories(),
        'format_colors': FORMAT_COLORS,
        'render_stars': render_stars,
        'now': datetime.utcnow(),
    }


# ── Public Routes ────────────────────────────────────────────────

@app.route('/')
def index():
    featured = Document.query.order_by(Document.rating.desc()).limit(8).all()
    hot = Document.query.order_by(Document.download_count.desc()).limit(12).all()
    recent = Document.query.order_by(Document.created_at.desc()).limit(8).all()
    return render_template('index.html', featured=featured, hot=hot, recent=recent)


@app.route('/search')
def search():
    q = request.args.get('q', '').strip()
    fmt = request.args.get('format', '')
    sort = request.args.get('sort', 'relevance')
    page = request.args.get('page', 1, type=int)

    query = Document.query

    if q:
        like = f'%{q}%'
        query = query.filter(
            db.or_(
                Document.title.ilike(like),
                Document.description.ilike(like),
                Document.tags.ilike(like),
            )
        )

    if fmt and fmt in FORMAT_COLORS:
        query = query.filter(Document.format == fmt)

    if sort == 'time':
        query = query.order_by(Document.created_at.desc())
    elif sort == 'downloads':
        query = query.order_by(Document.download_count.desc())
    elif sort == 'rating':
        query = query.order_by(Document.rating.desc())
    else:
        # relevance – title match first, then download count
        if q:
            query = query.order_by(
                db.case(
                    (Document.title.ilike(f'%{q}%'), 0),
                    else_=1,
                ),
                Document.download_count.desc(),
            )
        else:
            query = query.order_by(Document.download_count.desc())

    pagination = query.paginate(page=page, per_page=PER_PAGE, error_out=False)
    return render_template(
        'search.html',
        documents=pagination.items,
        pagination=pagination,
        query=q,
        current_format=fmt,
        current_sort=sort,
    )


@app.route('/doc/<int:doc_id>')
def detail(doc_id):
    doc = Document.query.get_or_404(doc_id)
    doc.view_count += 1
    db.session.commit()

    comments = Comment.query.filter_by(document_id=doc_id)\
        .order_by(Comment.created_at.desc()).limit(50).all()

    related = Document.query.filter(
        Document.category_id == doc.category_id,
        Document.id != doc.id,
    ).order_by(Document.download_count.desc()).limit(8).all()

    is_collected = False
    user = get_current_user()
    if user:
        is_collected = Collection.query.filter_by(
            user_id=user.id, document_id=doc_id
        ).first() is not None

    return render_template(
        'detail.html',
        doc=doc,
        comments=comments,
        related=related,
        is_collected=is_collected,
    )


@app.route('/category/<slug>')
def category(slug):
    cat = Category.query.filter_by(slug=slug).first_or_404()
    subcats = Category.query.filter_by(parent_id=cat.id).all()

    fmt = request.args.get('format', '')
    sort = request.args.get('sort', 'downloads')
    sub = request.args.get('sub', '')
    page = request.args.get('page', 1, type=int)

    # Include documents from this category and all its subcategories
    cat_ids = [cat.id] + [sc.id for sc in subcats]
    query = Document.query.filter(Document.category_id.in_(cat_ids))

    if sub:
        query = query.filter(Document.subcategory == sub)

    if fmt and fmt in FORMAT_COLORS:
        query = query.filter(Document.format == fmt)

    if sort == 'time':
        query = query.order_by(Document.created_at.desc())
    elif sort == 'rating':
        query = query.order_by(Document.rating.desc())
    else:
        query = query.order_by(Document.download_count.desc())

    pagination = query.paginate(page=page, per_page=PER_PAGE, error_out=False)
    return render_template(
        'category.html',
        category=cat,
        subcats=subcats,
        documents=pagination.items,
        pagination=pagination,
        current_format=fmt,
        current_sort=sort,
        current_sub=sub,
    )


@app.route('/user/<int:user_id>')
def user_profile(user_id):
    user = User.query.get_or_404(user_id)
    tab = request.args.get('tab', 'uploads')
    page = request.args.get('page', 1, type=int)

    if tab == 'downloads':
        # Simulated - just show random docs
        pagination = Document.query.order_by(Document.created_at.desc())\
            .paginate(page=page, per_page=PER_PAGE, error_out=False)
    elif tab == 'collections':
        doc_ids = [c.document_id for c in
                   Collection.query.filter_by(user_id=user_id).all()]
        if doc_ids:
            pagination = Document.query.filter(Document.id.in_(doc_ids))\
                .paginate(page=page, per_page=PER_PAGE, error_out=False)
        else:
            pagination = Document.query.filter(Document.id < 0)\
                .paginate(page=page, per_page=PER_PAGE, error_out=False)
    else:  # uploads
        pagination = Document.query.filter_by(author_id=user_id)\
            .order_by(Document.created_at.desc())\
            .paginate(page=page, per_page=PER_PAGE, error_out=False)

    return render_template(
        'user.html',
        profile_user=user,
        documents=pagination.items,
        pagination=pagination,
        current_tab=tab,
    )


@app.route('/upload', methods=['GET', 'POST'])
def upload():
    user = get_current_user()
    if not user:
        flash('请先登录后再上传文档', 'warning')
        return redirect(url_for('login'))

    categories = get_top_categories()

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        cat_id = request.form.get('category_id', type=int)
        fmt = request.form.get('format', 'doc')
        tags = request.form.get('tags', '').strip()
        price = request.form.get('price', 0, type=int)

        if not title:
            flash('请输入文档标题', 'error')
            return render_template('upload.html', categories=categories)

        doc = Document(
            title=title,
            description=description,
            content_preview=f'《{title}》文档预览内容\n\n{description}',
            format=fmt,
            category_id=cat_id,
            author_id=user.id,
            pages=1,
            file_size='0KB',
            tags=tags,
            price=price,
        )
        db.session.add(doc)
        user.upload_count += 1
        db.session.commit()
        flash('文档上传成功！', 'success')
        return redirect(url_for('detail', doc_id=doc.id))

    return render_template('upload.html', categories=categories)


@app.route('/vip')
def vip():
    user = get_current_user()
    return render_template('vip.html', user=user)


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        if not username:
            flash('请输入用户名', 'error')
            return render_template('login.html')

        user = User.query.filter_by(username=username).first()
        if not user:
            # auto-create
            user = User(username=username, level=1, points=100)
            db.session.add(user)
            db.session.commit()

        session['user_id'] = user.id
        flash(f'欢迎回来，{user.username}！', 'success')
        next_url = request.args.get('next', url_for('index'))
        return redirect(next_url)

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.pop('user_id', None)
    flash('已退出登录', 'info')
    return redirect(url_for('index'))


# ── AJAX Actions ─────────────────────────────────────────────────

@app.route('/api/collect', methods=['POST'])
def api_collect():
    user = get_current_user()
    if not user:
        return jsonify({'success': False, 'message': '请先登录'}), 401

    doc_id = request.json.get('document_id')
    existing = Collection.query.filter_by(user_id=user.id, document_id=doc_id).first()
    if existing:
        db.session.delete(existing)
        db.session.commit()
        return jsonify({'success': True, 'collected': False, 'message': '已取消收藏'})
    else:
        col = Collection(user_id=user.id, document_id=doc_id)
        db.session.add(col)
        db.session.commit()
        return jsonify({'success': True, 'collected': True, 'message': '收藏成功'})


@app.route('/api/comment', methods=['POST'])
def api_comment():
    user = get_current_user()
    if not user:
        return jsonify({'success': False, 'message': '请先登录'}), 401

    doc_id = request.json.get('document_id')
    content = request.json.get('content', '').strip()
    rating = request.json.get('rating', 5)

    if not content:
        return jsonify({'success': False, 'message': '评论内容不能为空'}), 400

    comment = Comment(
        document_id=doc_id,
        user_id=user.id,
        content=content,
        rating=rating,
    )
    db.session.add(comment)
    db.session.commit()

    return jsonify({
        'success': True,
        'message': '评论成功',
        'comment': {
            'id': comment.id,
            'content': comment.content,
            'rating': comment.rating,
            'username': user.username,
            'created_at': comment.created_at.strftime('%Y-%m-%d %H:%M'),
        },
    })


@app.route('/api/toggle_vip', methods=['POST'])
def api_toggle_vip():
    user = get_current_user()
    if not user:
        return jsonify({'success': False, 'message': '请先登录'}), 401

    user.is_vip = not user.is_vip
    db.session.commit()
    return jsonify({'success': True, 'is_vip': user.is_vip})


# ── Hidden Env-Support Routes ────────────────────────────────────

@app.route('/env/reset', methods=['POST'])
def env_reset():
    seed_database(app)
    return jsonify({'success': True, 'message': 'Database reset to seed state'})


@app.route('/env/state', methods=['GET'])
def env_state():
    return jsonify({
        'documents_count': Document.query.count(),
        'users_count': User.query.count(),
        'categories_count': Category.query.count(),
        'comments_count': Comment.query.count(),
        'collections_count': Collection.query.count(),
        'logged_in_user': get_current_user().to_dict() if get_current_user() else None,
    })


@app.route('/env/login', methods=['POST'])
def env_login():
    data = request.json or {}
    user_id = data.get('user_id')
    username = data.get('username')

    if user_id:
        user = User.query.get(user_id)
    elif username:
        user = User.query.filter_by(username=username).first()
    else:
        return jsonify({'success': False, 'message': 'Provide user_id or username'}), 400

    if not user:
        return jsonify({'success': False, 'message': 'User not found'}), 404

    session['user_id'] = user.id
    return jsonify({'success': True, 'user': user.to_dict()})


@app.route('/env/add_document', methods=['POST'])
def env_add_document():
    data = request.json or {}
    doc = Document(
        title=data.get('title', 'Untitled'),
        description=data.get('description', ''),
        content_preview=data.get('content_preview', ''),
        format=data.get('format', 'doc'),
        category_id=data.get('category_id'),
        subcategory=data.get('subcategory', ''),
        author_id=data.get('author_id', 1),
        pages=data.get('pages', 1),
        file_size=data.get('file_size', '1.0MB'),
        download_count=data.get('download_count', 0),
        view_count=data.get('view_count', 0),
        rating=data.get('rating', 4.0),
        rating_count=data.get('rating_count', 0),
        tags=data.get('tags', ''),
        price=data.get('price', 0),
        is_vip_only=data.get('is_vip_only', False),
    )
    db.session.add(doc)
    db.session.commit()
    return jsonify({'success': True, 'document': doc.to_dict()})


@app.route('/env/add_comment', methods=['POST'])
def env_add_comment():
    data = request.json or {}
    comment = Comment(
        document_id=data.get('document_id'),
        user_id=data.get('user_id', 1),
        content=data.get('content', ''),
        rating=data.get('rating', 5),
    )
    db.session.add(comment)
    db.session.commit()
    return jsonify({'success': True, 'comment': comment.to_dict()})


# ── Bootstrap ────────────────────────────────────────────────────

def init_db():
    """Initialize DB and seed if empty."""
    with app.app_context():
        db.create_all()
        if Document.query.count() == 0:
            seed_database(app)


if __name__ == '__main__':
    os.makedirs(os.path.join(os.path.dirname(__file__), 'data'), exist_ok=True)
    init_db()
    app.run(host='0.0.0.0', port=5000, debug=True)
