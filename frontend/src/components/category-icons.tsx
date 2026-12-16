"use client";

import {
  BookOpen, Car, Coffee, Dumbbell, Film, Gift, GraduationCap, HeartPulse, House, Plane,
  Receipt, Shirt, ShoppingBag, ShoppingCart, Smartphone, Tag, Utensils, Zap,
} from "lucide-react";

export const CATEGORY_ICONS: Record<string, { label: string; icon: typeof Tag }> = {
  utensils: { label: "Food", icon: Utensils },
  "shopping-cart": { label: "Groceries", icon: ShoppingCart },
  car: { label: "Transport", icon: Car },
  receipt: { label: "Bills", icon: Receipt },
  zap: { label: "Utilities", icon: Zap },
  "shopping-bag": { label: "Shopping", icon: ShoppingBag },
  shirt: { label: "Clothes", icon: Shirt },
  "heart-pulse": { label: "Health", icon: HeartPulse },
  dumbbell: { label: "Fitness", icon: Dumbbell },
  film: { label: "Fun", icon: Film },
  coffee: { label: "Cafés", icon: Coffee },
  smartphone: { label: "Mobile", icon: Smartphone },
  "graduation-cap": { label: "Education", icon: GraduationCap },
  "book-open": { label: "Books", icon: BookOpen },
  house: { label: "Home", icon: House },
  plane: { label: "Travel", icon: Plane },
  gift: { label: "Gifts", icon: Gift },
  tag: { label: "Other", icon: Tag },
};

export function CategoryIcon({ name, size = 15 }: { name?: string | null; size?: number }) {
  const Icon = (name && CATEGORY_ICONS[name]?.icon) || Tag;
  return <Icon size={size}/>;
}
