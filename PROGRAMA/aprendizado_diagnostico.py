"""Smoothing of self-reported print outcomes. Advice only, never causal."""
from math import sqrt

def estimate(history, *, matched, profile, minimum=20):
    if not profile or not matched:
        return None
    qualified=[h for h in history if h.get('perfil','').casefold()==profile.casefold()
               and set(h.get('evidencias',[]))==matched and h.get('origem')=='relato_usuario'
               and h.get('confianca')=='autodeclarado' and h.get('resultado') in ('melhorou','sem_mudanca','piorou')]
    # Duplicates with the same context, observation, intervention and result are one report.
    distinct={(h.get('observacao','').strip().casefold(),h.get('correcao','').strip().casefold(),
               h.get('observado','').strip().casefold(),h['resultado']) for h in qualified}
    n=len(distinct)
    if n<minimum:
        return None
    k=sum(x[-1]=='melhorou' for x in distinct)
    p=k/n; z=1.96; den=1+z*z/n
    center=(p+z*z/(2*n))/den
    half=z*sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return {'suporte':n,'melhorou':k,'fracao_suavizada':(k+1)/(n+2),
            'intervalo_wilson_95_amostral':[max(0.,center-half),min(1.,center+half)],
            'origem':'relatos_autodeclarados','causal':False}
