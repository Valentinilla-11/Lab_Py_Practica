from database import Cart

# Función auxiliar para calcular el precio total de la venta
# Defines una función que recibe un objeto cart (un carrito de la base de datos) y va a devolver un número decimal (float), que será el precio total.
def calculate_cart_total(cart: Cart) -> float:
    if not cart or not cart.products:
        return 0.0
    return sum(
        item.product.price * item.quantity
        for item in cart.products
        if item.product
    )

# item es una variable inventada por nosotros en el momento (un nombre temporal) para referirnos al objeto en el que estamos parados en cada "vuelta" del bucle.

# .product: Gracias a que en tu clase CartProduct pusiste product = relationship("Product", ...), puedes saltar desde la tabla intermedia directo al objeto Producto real.