from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


class Category(db.Model):
    __tablename__ = 'categories'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    slug = db.Column(db.String(100), nullable=False, unique=True)
    description = db.Column(db.Text, default='')
    icon = db.Column(db.String(50), default='')
    parent_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    sort_order = db.Column(db.Integer, default=0)

    children = db.relationship('Category', backref=db.backref('parent', remote_side=[id]), lazy='dynamic')
    documents = db.relationship('Document', backref='category', lazy='dynamic')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'slug': self.slug,
            'description': self.description,
            'icon': self.icon,
            'parent_id': self.parent_id,
            'sort_order': self.sort_order,
        }


class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), nullable=False, unique=True)
    avatar_url = db.Column(db.String(200), default='')
    level = db.Column(db.Integer, default=1)
    points = db.Column(db.Integer, default=0)
    bio = db.Column(db.Text, default='')
    is_vip = db.Column(db.Boolean, default=False)
    upload_count = db.Column(db.Integer, default=0)
    download_count = db.Column(db.Integer, default=0)
    follower_count = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    documents = db.relationship('Document', backref='author', lazy='dynamic')
    comments = db.relationship('Comment', backref='user', lazy='dynamic')
    collections = db.relationship('Collection', backref='user', lazy='dynamic')

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'avatar_url': self.avatar_url,
            'level': self.level,
            'points': self.points,
            'bio': self.bio,
            'is_vip': self.is_vip,
            'upload_count': self.upload_count,
            'download_count': self.download_count,
            'follower_count': self.follower_count,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class Document(db.Model):
    __tablename__ = 'documents'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, default='')
    content_preview = db.Column(db.Text, default='')
    format = db.Column(db.String(10), nullable=False, default='doc')
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    subcategory = db.Column(db.String(100), default='')
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    pages = db.Column(db.Integer, default=1)
    file_size = db.Column(db.String(20), default='1.0MB')
    download_count = db.Column(db.Integer, default=0)
    view_count = db.Column(db.Integer, default=0)
    rating = db.Column(db.Float, default=4.0)
    rating_count = db.Column(db.Integer, default=0)
    tags = db.Column(db.String(500), default='')
    price = db.Column(db.Integer, default=0)
    is_vip_only = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    comments = db.relationship('Comment', backref='document', lazy='dynamic')
    collections = db.relationship('Collection', backref='document', lazy='dynamic')

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'content_preview': self.content_preview,
            'format': self.format,
            'category_id': self.category_id,
            'subcategory': self.subcategory,
            'author_id': self.author_id,
            'pages': self.pages,
            'file_size': self.file_size,
            'download_count': self.download_count,
            'view_count': self.view_count,
            'rating': self.rating,
            'rating_count': self.rating_count,
            'tags': self.tags,
            'price': self.price,
            'is_vip_only': self.is_vip_only,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class Comment(db.Model):
    __tablename__ = 'comments'
    id = db.Column(db.Integer, primary_key=True)
    document_id = db.Column(db.Integer, db.ForeignKey('documents.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    content = db.Column(db.Text, nullable=False)
    rating = db.Column(db.Integer, default=5)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'document_id': self.document_id,
            'user_id': self.user_id,
            'content': self.content,
            'rating': self.rating,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class Collection(db.Model):
    __tablename__ = 'collections'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    document_id = db.Column(db.Integer, db.ForeignKey('documents.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'document_id': self.document_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
