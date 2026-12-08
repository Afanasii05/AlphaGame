using Alpha.Combat;
using Alpha.Enemies;
using Alpha.Interfaces;
using System.Collections;
using UnityEngine;

[RequireComponent(typeof(EnemyAI))]
[RequireComponent(typeof(Animator))]
[RequireComponent(typeof(Rigidbody))]

public abstract class EnemyController : MonoBehaviour
{
    protected Animator animator;
    protected EnemyCombatState enemyCombatState;
    public EnemyAI aiController;
    [SerializeField] Transform rig;
    [SerializeField] ParticleSystem stompVFX;
    [SerializeField] Transform stompPoint;
    [SerializeField] NpcAttributes npcAttributes;
    Vector3 rigRestPosition;
    Quaternion rigRestRotation;
    protected bool canActivateSpecialAttack;
    protected bool consumedSpecialAttack;


    private void Awake()
    {
        animator = GetComponent<Animator>();
        enemyCombatState = GetComponent<EnemyCombatState>();
        aiController = GetComponent<EnemyAI>();
        npcAttributes = GetComponent<NpcAttributes>();
        rigRestPosition = rig.localPosition;
        rigRestRotation = rig.localRotation;
    }
    private void OnEnable()  
    { 
        aiController.onTargetInAttackRange += HandleTargetInAttackRange;
        aiController.onTargetInLateralAttack += HandleTargetInLateralAttack;
        aiController.onCutDistanceToPlayer += HandleCutDistanceToPlayer;
        npcAttributes.onLowHealth += HandleLowHealth;
    }
    private void OnDisable() 
    {
        aiController.onTargetInAttackRange -= HandleTargetInAttackRange;
        aiController.onTargetInLateralAttack-= HandleTargetInLateralAttack;
        aiController.onCutDistanceToPlayer -= HandleCutDistanceToPlayer;
        npcAttributes.onLowHealth -= HandleLowHealth;
    }
    private void HandleLowHealth() => canActivateSpecialAttack = true;

    private void LateUpdate() => rig.localPosition = rigRestPosition;

    private void OnAnimatorMove()
    {
        EnemyActions action = enemyCombatState.currentAction;
        if (action == EnemyActions.None || !enemyCombatState.combatDef[action].hasItsOwnMovement) return;
        Vector3 delta;
        if (animator.isHuman)
            delta = animator.deltaPosition;
        else
            delta = transform.rotation * (rigRestRotation * (Quaternion.Inverse(transform.rotation) * animator.deltaPosition));

        aiController.agent.Move(delta * enemyCombatState.combatDef[action].movementMultiplierOnOwnMovement);
    }

    //Actiunile apelate din ENEMY AI -> actiuni still combat;
    private void HandleTargetInAttackRange() {enemyCombatState.TryStart(EnemyActions.Attack);}
    public abstract void HandleCutDistanceToPlayer();
    public virtual void HandleTargetInLateralAttack()
    {
        if (enemyCombatState.TryStart(EnemyActions.Stomp))
            StartCoroutine(PlayStompVFX(EnemyActions.Stomp));
    }

    protected IEnumerator PlayStompVFX(EnemyActions action)
    {
        if (stompVFX == null) yield break;
        while (!enemyCombatState.inActiveWindow())
        {
            if (enemyCombatState.currentAction != action) yield break;
            yield return null;
        }
        ParticleSystem fx = Instantiate(stompVFX, stompPoint.position, transform.rotation);
        fx.Play(true);
        Destroy(fx.gameObject, 3f);
    }
}
