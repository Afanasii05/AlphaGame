using UnityEngine;

public class CoffinAwakenAttack : MonoBehaviour
{
    [SerializeField] private Transform[] CoffinSpawnPoints;
    [SerializeField] private CoffinAwaken awakenCoffin; 
    public void coffinAttack()
    {
        for(int i = 0; i < CoffinSpawnPoints.Length; i++)
        {
            Transform spawnPoint = CoffinSpawnPoints[i];
            Instantiate(awakenCoffin, spawnPoint.position, spawnPoint.rotation);
        }
    }

    
}
