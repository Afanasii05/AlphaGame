using Alpha.Combat;
using UnityEngine;
public class HolyKnightController : EnemyController
{
    [SerializeField] CoffinAwakenAttack coffinAwakenAttack;
    public override void HandleCutDistanceToPlayer()
    {
        if(canActivateSpecialAttack&& !consumedSpecialAttack)
        {
            HandleTargetInSpecialAttack();
            consumedSpecialAttack = true;
        }
        else
        {
            enemyCombatState.TryStart(EnemyActions.Special);
        }
    }

    public override void HandleTargetInLateralAttack()
    {
        enemyCombatState.TryStart(EnemyActions.Spin);
    }
    public  void HandleTargetInSpecialAttack()
    {
        coffinAwakenAttack.coffinAttack();
        enemyCombatState.TryStart(EnemyActions.SpawnAttack);
    }
}
