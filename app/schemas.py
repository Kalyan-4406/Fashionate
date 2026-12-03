from typing import Literal
from pydantic import BaseModel, Field

Category = Literal['top','bottom','footwear','accessory','outerwear','dress']
Style = Literal['minimal','streetwear','classic','ethnic','casual']
Occasion = Literal['casual','date','party','work','wedding','travel']
Color = Literal['black','white','gray','beige','brown','navy','blue','green','olive','red','pink','purple','yellow','orange','teal']

class Garment(BaseModel):
    category: Category
    color: Color
    description: str = Field(default='', max_length=180)

class Profile(BaseModel):
    style: Style = 'minimal'
    occasion: Occasion = 'casual'
    budget: int = Field(default=5000, ge=200, le=1000000)
    presentation: Literal['masculine','feminine','any'] = 'any'
    favorite_colors: list[Color] = Field(default_factory=list, max_length=15)
    avoid_colors: list[Color] = Field(default_factory=list, max_length=15)
    clothing_size: str = Field(default='', max_length=20)
    shoe_size: str = Field(default='', max_length=20)

class OutfitRequest(BaseModel):
    anchor: Garment | None = None
    profile: Profile = Field(default_factory=Profile)
    wardrobe: list[Garment] = Field(default_factory=list, max_length=80)
    prompt: str = Field(default='', max_length=1000)
    use_ai: bool = False

class Slot(BaseModel):
    category: Category
    color: Color
    description: str = Field(min_length=1,max_length=150)

class Plan(BaseModel):
    title: str = Field(min_length=1,max_length=80)
    rationale: str = Field(min_length=1,max_length=350)
    slots: list[Slot] = Field(min_length=1,max_length=5)
