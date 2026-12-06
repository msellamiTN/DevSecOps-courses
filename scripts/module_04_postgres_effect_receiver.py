from scripts.module_04_import import load_hyphenated_module
_module = load_hyphenated_module(__file__, 'postgres_effect_receiver.py')
PostgresEffectReceiver = _module.PostgresEffectReceiver
StalePromotionEffect = _module.StalePromotionEffect
