from pydantic import BaseModel
from typing import List, Optional
from datetime import date, time

# ==========================================================
# Product
# ==========================================================

class ProductCreate(BaseModel):
    name: str
    price: float

    class Config:
        from_attributes = True

class ProductResponse(BaseModel):
    id: int 
    name: str
    price: float

    class Config:
        from_attributes = True

class ProductListResponse(BaseModel):
    products: List[ProductResponse]

class SingleProductResponse(BaseModel):
    product: ProductResponse 

# ==========================================================
# Cart / CartProduct
# ==========================================================

class CartCreate(BaseModel):
    creation_date: date
    status: str = "Abierto"
    client_id: int

    class Config:
        from_attributes = True

class CartProductAdd(BaseModel):
    product_id: int
    quantity: int

class CartUpdate(BaseModel):
    creation_date: Optional[date] = None
    status: Optional[str] = None
    client_id: Optional[int] = None

    class Config:
        from_attributes = True

# Representación de un producto DENTRO de la lista del carrito en la respuesta JSON de CartResponse 
class CartProductResponse(BaseModel):
    id: int
    product: ProductResponse 
    quantity: int

    class Config:
            from_attributes = True

class ClientResponseInCartOrSale(BaseModel):
    id: int
    name: str
    last_name: str
    mail: str

    class Config:
        from_attributes = True

# Al poner = [], le dices a Pydantic: "Si el carrito no tiene productos, no te preocupes, ponle una lista vacía [] por defecto".
# Ya que puede pasar de que el carrito aun no tenga productos
class CartResponse(BaseModel):
    id: int
    creation_date: date
    status: str
    client: ClientResponseInCartOrSale
    products: List[CartProductResponse] = []

    class Config:
        from_attributes = True

class CartResponseInSaleOrClient(BaseModel):
    id: int
    creation_date: date
    status: str
    products: List[CartProductResponse] = []

    class Config:
        from_attributes = True

class SingleCartResponse(BaseModel):
    cart: CartResponse

class CartListResponse(BaseModel):
    carts: List[CartResponse]

# ==========================================================
# Sale
# ==========================================================

class SaleCreate(BaseModel):
    date: date
    time: time 
    cart_id: int

    class Config:
        from_attributes = True 

class SaleCartUpdate(BaseModel):
    cart_id: int

class SaleResponse(BaseModel):
    id: int
    date: date
    time: time
    total_price: float
    client: ClientResponseInCartOrSale
    cart: Optional[CartResponseInSaleOrClient] = None

    class Config:
        from_attributes = True

class SaleResponseInClient(BaseModel):
    id: int
    date: date
    time: time
    total_price: float
    cart: Optional[CartResponseInSaleOrClient] = None

class SingleSaleResponse(BaseModel):
    sale: SaleResponse

class SaleListResponse(BaseModel):
    sales: List[SaleResponse]


# ==========================================================
# Client
# ==========================================================

class ClientCreate(BaseModel):
    name: str
    last_name: str
    mail: str

    class Config:
        from_attributes = True 


class ClientResponse(BaseModel):
    id: int
    name: str
    last_name: str
    mail: str

    class Config:
         from_attributes = True 


class SingleClientResponse(BaseModel):
    client: ClientResponse

class ClientListResponse(BaseModel):
    clients: List[ClientResponse]

class ClientResponseWithSales(BaseModel):
    id: int
    name: str
    last_name: str
    mail: str

    sales: List[SaleResponseInClient] = []

    class Config:
         from_attributes = True 


class SingleClientResponseWithSales(BaseModel):
    client: ClientResponseWithSales

class ClientListResponseWithSales(BaseModel):
    clients: List[ClientResponseWithSales]


class ClientResponseWithCarts(BaseModel):
    id: int
    name: str
    last_name: str
    mail: str
    carts: List[CartResponseInSaleOrClient] = []

    class Config:
        from_attributes = True


class SingleClientResponseWithCarts(BaseModel):
    client_with_carts: ClientResponseWithCarts


class ClientListResponseWithCarts(BaseModel):
    clients_with_carts: List[ClientResponseWithCarts]


# ==========================================================
# Membership
# ==========================================================

class CreateMembership(BaseModel):
    points: int
    renewal_date: date
    client_id: int

    class Config:
        from_attributes = True

class MembershipResponse(BaseModel):
    id: int
    points: int
    renewal_date: date
    client: ClientResponse

    class Config:
        from_attributes = True

class SingleMembershipResponse(BaseModel):
    membership: MembershipResponse

class MembershipListResponse(BaseModel):
    memberships: List[MembershipResponse]