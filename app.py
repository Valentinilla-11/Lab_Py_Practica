from fastapi import FastAPI, HTTPException, status, Query
from datetime import date
from database import Product, Sale, CartProduct, Cart, Client, Membership,db_session
from schema import (ProductCreate, ProductResponse, ProductListResponse, SingleProductResponse, SaleCreate, SaleResponse, SingleSaleResponse, 
                    CartCreate, CartResponse, SaleListResponse, SingleCartResponse, CartListResponse, SaleCartUpdate, CartProductAdd, CartUpdate,
                    ClientCreate, SingleClientResponse, ClientListResponse, SingleClientResponseWithSales, ClientListResponseWithSales,
                    SingleClientResponseWithCarts, ClientListResponseWithCarts, CreateMembership, SingleMembershipResponse, MembershipListResponse)
from utils import calculate_cart_total

app = FastAPI()

@app.get("/") # Decorador
def root(): # Llamarla root para indicar que responde a la ruta raíz.
    return {"message": "Holis Valentinilla"}

# ==========================================================
# Product
# ==========================================================

@app.post("/products", response_model=SingleProductResponse, status_code=status.HTTP_201_CREATED)
def create_product(product: ProductCreate):
    try:
        # Verificar si hay un producto con el mismo nombre
        existing = Product.query.filter_by(name=product.name).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A product with this name already exists"
            )

        new_product = Product(
            name=product.name,
            price=product.price
        )

        db_session.add(new_product)
        db_session.commit()
        db_session.refresh(new_product) # Aca se actualiza con los datos que te puede brindar la DB (como el ID)

        response = {"product": new_product}
        return response

    except HTTPException:
        raise

    except Exception as e:
        db_session.rollback()
        raise HTTPException( # La "f" de abajo es para que podamos pasarle la variable "e" sin convertirla en un string
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while trying to create product: {e}"
        )


@app.get("/products", response_model=ProductListResponse, status_code=status.HTTP_200_OK)
def get_products(
    price_min: float | None = Query(None, alias="price-min"),
    price_max: float | None = Query(None, alias="price-max")
):
    try: 

        if price_min and price_max and price_max < price_min:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El precio maximo debe ser mayor al precio minimo"
            )

        query = Product.query

        if price_min:
            query = query.filter(Product.price >= price_min)

        if price_max:
            query = query.filter(Product.price <= price_max)

        products = query.all()

        response = {"products": products}
        return response

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while trying to get products: {e}"
        )

@app.get("/products/high-price", response_model=ProductListResponse, status_code=status.HTTP_200_OK)
def get_high_price_products():
    try: 
        products = Product.query.order_by(Product.price.desc()).limit(5).all()

        return {"products": products}

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while trying to get products: {e}"
        )

@app.get("/products/{product_id}", response_model=SingleProductResponse, status_code=status.HTTP_200_OK)
def get_product(product_id: int):
    try:
        product = Product.query.get(product_id)

        if not product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Product not found"
            )

        response = {"product": product}
        return response

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException (
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while trying to get product: {e}"
        )


@app.put("/products/{product_id}", response_model=SingleProductResponse, status_code=status.HTTP_200_OK)
def update_product(product_id: int, product: ProductCreate):
    try:
        existing_product = Product.query.get(product_id)

        if not existing_product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Product not found"
            )

        # Sobreescribir los campos
        existing_product.name = product.name
        existing_product.price = product.price

        db_session.commit()
        db_session.refresh(existing_product)

        response = {"product": existing_product}
        return response

    except HTTPException:
        raise

    except Exception as e:
        db_session.rollback()
        raise HTTPException(
            status_code = status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while trying to update product: {e}"
        )  


@app.delete("/products/{product_id}", response_model=SingleProductResponse, status_code=status.HTTP_200_OK)
def delete_product(product_id: int):
    try:

        product = Product.query.get(product_id)

        if not product:
            raise HTTPException(
                status_code = status.HTTP_404_NOT_FOUND,
                detail="Product not found"
            )

        # Verificamos que el producto no este an algun carrito
        in_cart = CartProduct.query.filter_by(product_id=product_id).first()
        if in_cart:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete product because it is currently inside a cart"
            )

        # Convertimos y guardamos el objeto SQALchemy a Pydantic antes de borrarlo
        deleted_product = ProductResponse.model_validate(product)

        db_session.delete(product)
        db_session.commit()

        return {
            "message": "Product deleted successfully",
            "product": deleted_product
        }

    except HTTPException:
        raise

    except Exception as e:
        db_session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error ocurred while trying to delete product: {e}"
        )


# ==========================================================
# Cart 
# ==========================================================

@app.post("/carts", response_model=SingleCartResponse, status_code=status.HTTP_201_CREATED)
def create_cart(cart: CartCreate):
    try:

        client = Client.query.get(cart.client_id)

        if not client:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Client not found"
            )
        
        new_cart = Cart(
            creation_date=cart.creation_date,
            status=cart.status,
            client_id=cart.client_id
        )

        db_session.add(new_cart)
        db_session.commit()
        db_session.refresh(new_cart)

        return {"cart": new_cart}

    except HTTPException:
        raise

    except Exception as e:
        db_session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error ocurred while trying to create cart: {e}"
        )

@app.get("/carts", response_model=CartListResponse, status_code=status.HTTP_200_OK)
def get_carts():
    try:
        carts = Cart.query.all()

        return {"carts": carts}

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error ocurred while trying to get carts: {e}"
        )

@app.get("/carts/{cart_id}", response_model=SingleCartResponse, status_code=status.HTTP_200_OK)
def get_cart(cart_id: int):
    try: 
        cart = Cart.query.get(cart_id)

        if not cart:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cart not found"
            )

        return {"cart": cart}

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error ocurred while trying to get cart: {e}"
        )


@app.post("/carts/{cart_id}/products", response_model=SingleCartResponse, status_code=status.HTTP_200_OK)
def add_product_to_cart (cart_id: int, product_data: CartProductAdd):
    try:
        cart = Cart.query.get(cart_id)
        if not cart:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cart not found"
            )

        if cart.status != "Abierto" and cart.status != "abierto":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot add products to a closed cart"
            )

        if product_data.quantity <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Product quantity must be greater than 0"
            )

        product = Product.query.get(product_data.product_id)
        if not product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Product not found"
            )

        # La izquierda (cart_id) se refiere a la columna de la base de datos y la derecha (tambien cart_id) a la variable local que llegó como parámetro a la función.
        existing_product = CartProduct.query.filter_by(cart_id=cart_id, product_id=product_data.product_id).first()
        if existing_product:
            existing_product.quantity += product_data.quantity
        else:
            new_product= CartProduct(
                cart_id=cart_id,
                product_id=product_data.product_id,
                quantity=product_data.quantity
            )
            db_session.add(new_product)

        db_session.commit()
        db_session.refresh(cart)
        return {"cart": cart}

    except HTTPException:
        raise

    except Exception as e:
        db_session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while adding product to cart: {e}"
        )


@app.put("/carts/{cart_id}", response_model=SingleCartResponse, status_code=status.HTTP_200_OK)
def update_cart(cart_id: int, cart_update: CartUpdate):
    try:
        cart = Cart.query.get(cart_id)

        if not cart:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cart not found"
            )

        # Un carrito asociado a una venta no puede ser modificado
        if cart.sale is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A cart associated with a sale cannot be modified"
            )

        if cart_update.client_id is not None:
            client = Client.query.get(cart_update.client_id)

        if not client:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Client not found"
            )

        cart.client_id = cart_update.client_id

        if cart_update.creation_date is not None:
            cart.creation_date=cart_update.creation_date

        if cart_update.status is not None:
            cart.status=cart_update.status

        db_session.commit()
        db_session.refresh(cart)

        return {"cart": cart}

    except HTTPException:
        raise

    except Exception as e:
        db_session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while updating the cart: {e}"
        )

@app.delete("/carts/{cart_id}/products/{product_id}", response_model=SingleCartResponse, status_code=status.HTTP_200_OK)
def remove_product_from_cart(cart_id: int, product_id: int):
    try:
        cart = Cart.query.get(cart_id)

        if not cart:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cart not found"
            )

        if cart.status != "Abierto" and cart.status != "abierto":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot remove products from a closed cart"
            )

        product = Product.query.get(product_id)

        if not product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Product not found"
            )

        # Verificar que el producto se encuentre dentro del carrito
        product_in_cart = CartProduct.query.filter_by(cart_id=cart_id, product_id=product_id).first()
        if not product_in_cart:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Product not found in this cart"
            )

        db_session.delete(product_in_cart)
        db_session.commit()
        db_session.refresh(cart)

        return {"cart": cart}

    except HTTPException:
        raise

    except Exception as e:
        db_session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while removing product from cart: {e}"
        )


@app.delete("/carts/{cart_id}", response_model=SingleCartResponse, status_code=status.HTTP_200_OK)
def delete_cart(cart_id: int):
    try:
        cart = Cart.query.get(cart_id)

        if not cart:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cart not found"
            )

        # Verificar si pertenece a una venta
        if cart.sale:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete a cart that is associated with a sale"
            )

        # Convertir el objeto de SQLAlchemy (cart) en una instancia del esquema de Pydantic (CartResponse)
        deleted_cart = CartResponse.model_validate(cart)

        db_session.delete(cart)
        db_session.commit()

        return {
            "message": "Cart deleted successfully",
            "cart": deleted_cart
        }

    except HTTPException:
            raise

    except Exception as e:
        db_session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while removing product from cart: {e}"
        )

# * ==========================================================
# * LO DE ARRIBA LO MODIFICASTE
# * ==========================================================    

# ==========================================================
# Sale
# ==========================================================

@app.post("/sales", response_model=SingleSaleResponse, status_code=status.HTTP_201_CREATED)
def create_sale(sale_data: SaleCreate):
    try: 
        cart = Cart.query.get(sale_data.cart_id)

        if not cart:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cart not found"
            )

        # Solo se permite asociar a una venta un carrito cerrado
        if cart.status == "Abierto" or cart.status == "abierto":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot assign an open cart to a sale. Close the cart first."
            )

        # Verificar que el carrito no esté asignado a otra venta (Relación 1 a 1)
        existing_sale = Sale.query.filter_by(cart_id=sale_data.cart_id).first()

        if existing_sale:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This cart is already assigned to another sale"
            )

        # Calculamos el total con los precios actuales antes de guardar la venta
        total = calculate_cart_total(cart)

        sale = Sale(
            date = sale_data.date,
            time = sale_data.time,
            total_price = total,
            cart_id = sale_data.cart_id,
            client_id = cart.client_id
        )

        db_session.add(sale)
        db_session.commit()
        db_session.refresh(sale)

        return {"sale": sale}

    except HTTPException:
        raise

    except Exception as e:
        db_session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while trying to create sale: {e}"
        )


@app.get("/sales", response_model=SaleListResponse, status_code=status.HTTP_200_OK)
def get_sales(
    date_from: date | None = Query(None, alias="date-from"),
    date_to: date | None = Query(None, alias="date-to")
):
    try:

        # Verifica si el suaurio agrego un desde y un hasta y si el desde es mayor que el hasta
        if date_from and date_to and date_from > date_to:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="date-from must be before or equal to date-to"
            )

        query = Sale.query 

        if date_from:
            query = query.filter(Sale.date >= date_from)

        if date_to:
            query = query.filter(Sale.date <= date_to)

        sales = query.all()

        return {"sales": sales}

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while trying to get sales: {e}"
        )


@app.get("/sales/most-profitable", response_model=SaleListResponse, status_code=status.HTTP_200_OK)
def get_most_profitable_sales():
    try:

        sales = Sale.query.order_by(Sale.total_price.desc()).limit(5).all()

        return {"sales": sales}

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while trying to get most profitable sales: {e}"
        )



@app.get("/sales/{sale_id}", response_model=SingleSaleResponse, status_code=status.HTTP_200_OK)
def get_sale(sale_id: int):
    try:

        sale = Sale.query.get(sale_id)

        if not sale:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Sale not found"
            )

        return {"sale": sale}

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error ocurred while trying to get sale: {e}"
        )


@app.post("/sales/{sale_id}/carts", response_model=SingleSaleResponse, status_code=status.HTTP_200_OK)
def update_sale_cart(sale_id: int, sale_data: SaleCartUpdate):
    try:
        sale = Sale.query.get(sale_id)

        if not sale:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Sale not found"
            )

        # Verificar que el carrito enviado exista
        cart = Cart.query.get(sale_data.cart_id)

        if not cart:
           raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cart not found"
            )

        # Verificar que el carrito este cerrado
        if cart.status == "Abierto" and cart.status == "abierto":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot assign an open cart to a sale. Close the cart first.Cannot assign an open cart to a sale. Close the cart first."
            )

        # Verificar que el carrito NO este asociado a otra venta
        if cart.sale:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This cart is already assigned to another sale"
            )

        sale.cart_id = sale_data.cart_id

        sale.total_price = calculate_cart_total(cart)

        db_session.commit()
        db_session.refresh(sale)

        return {"sale": sale}

    except HTTPException:
        raise

    except Exception as e:
        db_session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while updating sale's cart: {e}"
        )


@app.put("/sales/{sale_id}", response_model=SingleSaleResponse, status_code=status.HTTP_200_OK)
def update_sale(sale_id: int, sale_data: SaleCreate):
    try:

        sale = Sale.query.get(sale_id)

        if not sale:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Sale not found"
            )

        cart = Cart.query.get(sale_data.cart_id)

        if not cart:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cart not found"
            )

        if cart.status == "Abierto":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only closed carts can be assigned to a sale"
            )

        # Verifica de esta forma ya que puede que el cliente envia el mismo carrito y si es asi entonces va a dar error ya que la misma venta 
        # tiene ese carrito y al chequear dara error
        other_sale_witch_cart = Sale.query.filter_by(cart_id=sale_data.cart_id).first()

        if other_sale_witch_cart and other_sale_witch_cart.id != sale_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This cart is already associated with another sale"
            )

        sale.date=sale_data.date
        sale.time=sale_data.time
        sale.cart_id=sale_data.cart_id
        sale.total_price = calculate_cart_total(cart)
        sale.client_id = cart.client_id

        db_session.commit()
        db_session.refresh(sale)

        return {"sale": sale}

    except HTTPException:
        raise

    except Exception as e:
        db_session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while trying to update sale: {e}"
        )
    

@app.delete("/sales/{sale_id}", response_model=SingleSaleResponse, status_code=status.HTTP_200_OK)
def delete_sale(sale_id: int):
    try: 

        sale = Sale.query.get(sale_id)

        if not sale:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Sale not found"
            )

        deleted_sale = SaleResponse.model_validate(sale)

        db_session.delete(sale)
        db_session.commit()

        return {
            "message": "Sale deleted successfully",
            "sale": deleted_sale
        }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error ocurred while trying to delete sale: {e}"
        )

# ==========================================================
# Client
# ==========================================================

@app.post("/clients", response_model=SingleClientResponse, status_code=status.HTTP_201_CREATED)
def create_client(client: ClientCreate):
    try:

        new_client = Client(
            name = client.name,
            last_name = client.last_name,
            mail = client.mail
        )

        db_session.add(new_client)
        db_session.commit()
        db_session.refresh(new_client)

        return {"client": new_client}

    except Exception as e:
        db_session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error ocurred while trying to create client: {e}"
        )

@app.get("/clients", response_model=ClientListResponse, status_code=status.HTTP_200_OK)
def get_clients():
    try:
        clients = Client.query.all()

        return {"clients": clients}

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error ocurred while trying to get clients: {e}"
        )

@app.get("/clients/sales", response_model=ClientListResponseWithSales, status_code=status.HTTP_200_OK)
def get_clients_with_sales():
    try:
        clients = Client.query.all()

        return {"clients": clients}

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error ocurred while trying to get clients: {e}"
        )

@app.get("/clients/carts", response_model=ClientListResponseWithCarts, status_code=status.HTTP_200_OK)
def get_clients_with_carts():
    try: 
        clients = Client.query.all()

        return {"clients_with_carts": clients}

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error ocurred while trying to get clients: {e}"
        )

@app.get("/clients/{client_id}", response_model=SingleClientResponse, status_code=status.HTTP_200_OK)
def get_client(client_id: int):
    try:
        client = Client.query.get(client_id)

        if not client:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Client not found"
            )

        return {"client": client}

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error ocurred while trying to get client: {e}"
        )

@app.get("/clients/{client_id}/sales", response_model=SingleClientResponseWithSales, status_code=status.HTTP_200_OK)
def get_client_with_sales(client_id: int):
    try:
        client = Client.query.get(client_id)

        if not client:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Client not found"
            )

        return {"client": client}

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error ocurred while trying to get client: {e}"
        )


@app.get("/clients/{client_id}/carts", response_model=SingleClientResponseWithCarts, status_code=status.HTTP_200_OK)
def get_client_with_carts(client_id: int):
    try:
        client = Client.query.get(client_id)

        if not client:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Client not found"
            )

        return {"client_with_carts": client}

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error ocurred while trying to get client: {e}"
        )

# ==========================================================
# Membership
# ==========================================================

@app.post("/membership", response_model=SingleMembershipResponse, status_code=status.HTTP_201_CREATED)
def create_membership(membership_data: CreateMembership):
    try:

        client = Client.query.get(membership_data.client_id)

        if not client:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Client not found"
            )

        membership = Membership(
            points = membership_data.points,
            renewal_date = membership_data.renewal_date,
            client_id = membership_data.client_id
        )

        db_session.add(membership)
        db_session.commit()
        db_session.refresh(membership)

        return {"membership": membership}

    except HTTPException:
        raise

    except Exception as e:
        db_session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error ocurred while trying to create membership: {e}"
        )


@app.get("/memberships", response_model=MembershipListResponse, status_code=status.HTTP_200_OK)
def get_memberships():
    try:

        memberships = Membership.query.all()

        return {"memberships": memberships}

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error ocurred while trying to get memberships: {e}"
        )

