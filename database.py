from sqlalchemy import create_engine, Column, Integer, String, Float, Date, Time, ForeignKey
from sqlalchemy.orm import declarative_base, sessionmaker, scoped_session, relationship

# La base de datos va a ser SQLite y el archivo se va a llamar database.db
DATABASE_URL = "sqlite:///./database.db"

# El objeto que permite que SQAlchemy se comunique con SQLite (engine = el motor)
engine = create_engine(
    DATABASE_URL,

    # "Cuando te conectes, hacelo con esta configuración extra" y "Desactivá esa restricción de hilo único (el que abrio la conexion es el unico que puede usarla); 
    # confío en que mi aplicación va a manejar las conexiones de manera segura"
    connect_args={"check_same_thread": False}
)

db_session = scoped_session( # Scoped_session envuelve al sessionmaker y le agrega control (para no abrir y cerrar sesion manualmente)
    sessionmaker(bind=engine) # Si tuviera tanto SQLite y PostgreSQL podria hacer engine_usuarios, engine_productos y distintas sesiones vinculadas a cada uno con bind.
)

# Base nos sirve para que SQLAlchemy sepa cuales son las clases que representan tablas en la BD
Base = declarative_base()

# "Agregale a Base una propiedad llamada query que utilice db_session para hacer consultas" y como las clases heredan de base tambien heredan query
Base.query = db_session.query_property()

class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, autoincrement=True, nullable=False)
    name = Column(String(50), nullable=False)
    price = Column(Float, nullable=False)

    # --- Relacion hacia la tabla intermedia ---
    # Primer argumento es el nombre de la clase de python    
    # "back_populates" es el nombre del atributo que declare en la otra clase                                                                
    cart_products = relationship("CartProduct", back_populates="product")


# CASCADE: Si el carrito con id = 5 es eliminado de la tabla carts, la base de datos automáticamente buscará en la tabla intermedia cart_products todos los registros que tengan cart_id = 5 y los borrará también en cascada.
class CartProduct(Base):
    __tablename__ = "cart_products"

    id = Column(Integer, primary_key=True, autoincrement=True, nullable=False)
    cart_id = Column(Integer, ForeignKey("carts.id", ondelete="CASCADE"), nullable=False)  # ondelete="CASCADE" -> Si se elimina el registro padre, se borran automáticamente todos los registros hijos asociados a él (realmente esto no influye aca, solo si modificamos desde otro lado por una consulta SQL)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    quantity = Column(Integer, nullable=False)

    product = relationship("Product", back_populates="cart_products")
    cart = relationship("Cart", back_populates="products")
    

class Cart(Base):
    __tablename__ = "carts"

    id = Column(Integer, primary_key=True, autoincrement=True, nullable=False)
    creation_date = Column(Date, nullable=False)
    status = Column(String(20), nullable=False, default="Abierto")

    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False)

    # cascade(...) -> todas las acciones como eliminar carrito se propagan a sus items (esto si es 100% necesario)
    # sin esto al eliminar un carrito, el producto sigue en cartProduct pero con cart_id = NULL 
    products = relationship("CartProduct", back_populates="cart", cascade="all, delete-orphan")

    # Relación 1 a 1 con la venta (uselist=False indica que es objeto único, no lista)
    # Va en donde NO esta la clave foranea (de esta relacion) 
    sale = relationship("Sale", back_populates="cart", uselist=False)

    client = relationship("Client", back_populates="carts")


class Sale(Base):
    __tablename__ = "sales"

    id = Column(Integer, primary_key=True, autoincrement=True, nullable=False)
    date = Column(Date, nullable=False)
    time = Column(Time, nullable=False)

    total_price = Column(Float, nullable=False, default=0.0)

    # Este cart_id en la tabla de ventas es exclusivo. Si el Carrito #5 ya está asociado a una venta, prohíbe que otra venta vuelva a usar el Carrito #5.
    cart_id = Column(Integer, ForeignKey("carts.id"), unique=True, nullable=False)

    client_id= Column(Integer, ForeignKey("clients.id"), nullable=False)

    cart = relationship("Cart", back_populates="sale")

    client = relationship("Client", back_populates="sales")
    
class Client(Base):
    __tablename__= "clients"

    id = Column(Integer, primary_key=True, autoincrement=True, nullable=False)
    name = Column(String(30), nullable=False)
    last_name = Column(String(20), nullable=False)
    mail = Column(String(50), nullable=False)

    carts = relationship("Cart", back_populates="client", cascade="all, delete-orphan")

    sales = relationship("Sale", back_populates="client", cascade="all, delete-orphan")

    membership = relationship("Membership", back_populates="client", uselist=False, cascade="all, delete-orphan")


class Membership(Base):
    __tablename__ = "memberships"

    id = Column(Integer, primary_key=True, autoincrement=True, nullable=False)
    points = Column(Integer, nullable=False)
    renewal_date = Column(Date, nullable=False)

    client_id = Column(Integer, ForeignKey("clients.id"), unique=True, nullable=False)

    client = relationship("Client", back_populates="membership")

# Crea las tablas que esten definidas en Base si todavia no existen
Base.metadata.create_all(engine, Base.metadata.tables.values(), checkfirst=True)